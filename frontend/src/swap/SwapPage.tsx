import { useChainModal, useConnectModal } from '@rainbow-me/rainbowkit'
import { skipToken, useQuery } from '@tanstack/react-query'
import { useCallback, useEffect, useState } from 'react'
import { useConfig, useWatchBlockNumber } from 'wagmi'
import { describeContractError } from '../lib/contractErrors.ts'
import { getContract } from '../lib/deployments.ts'
import { formatTokenAmount, parseTokenAmount } from '../lib/tokenAmounts.ts'
import { useContractTransaction } from '../lib/useContractTransaction.ts'
import { useTokenAllowance, useTokenBalance } from '../lib/useToken.ts'
import { displaySwapAmount, minimumReceived, parseSlippage, prepareSwap, readSwapQuote } from './swapQuote.ts'
import type { SwapQuote } from './swapQuote.ts'
import { isLargeSwap, MEMO_LENGTH } from './receiptMemo.ts'
import { SandwichRisk } from './SandwichRisk.tsx'
import { useReceiptMemo } from './useReceiptMemo.ts'
import './SwapPage.css'

const slippagePresets = ['0.1', '0.5', '1']
const tka = { name: 'TokenA', symbol: 'TKA' }
const tkb = { name: 'TokenB', symbol: 'TKB' }

function readAmount(input: string) {
  try {
    return parseTokenAmount(input)
  } catch {
    return undefined
  }
}

function showBalance(value: bigint | undefined) {
  return value === undefined ? '—' : displaySwapAmount(value)
}

export function SwapPage() {
  const [reverse, setReverse] = useState(false)
  const [input, setInput] = useState('')
  const [quotedAmount, setQuotedAmount] = useState<bigint>()
  const [slippage, setSlippage] = useState('0.5')
  const [customSlippage, setCustomSlippage] = useState(false)
  const [activeAction, setActiveAction] = useState<'approve' | 'swap'>()
  const [review, setReview] = useState<{ previous: SwapQuote; fresh: SwapQuote }>()
  const [submission, setSubmission] = useState<{ quote: SwapQuote; minimum: bigint }>()
  const [notice, setNotice] = useState('')
  const [memo, setMemo] = useState('')
  const receiptMemo = useReceiptMemo()
  const memoBusy = receiptMemo.status?.phase === 'signing' || receiptMemo.status?.phase === 'sending'

  const config = useConfig()
  const transaction = useContractTransaction()
  const { openConnectModal } = useConnectModal()
  const { openChainModal } = useChainModal()
  const [from, to] = reverse ? [tkb, tka] : [tka, tkb]
  const { account, deployment, token, balance: fromBalance } = useTokenBalance(from.name)
  const { token: toToken, balance: toBalance } = useTokenBalance(to.name)
  const router = deployment.status === 'ready' ? getContract(deployment.deployment, 'AMMRouter') : undefined
  const pair = deployment.status === 'ready' ? getContract(deployment.deployment, 'AMMPair') : undefined
  const { allowance } = useTokenAllowance(from.name, router?.address)

  const amount = readAmount(input)
  const slippageBps = parseSlippage(slippage)
  const canQuote = account.isConnected && account.chainId !== undefined && token && pair && router
  const request = canQuote && account.chainId !== undefined && quotedAmount !== undefined
    && quotedAmount > 0n && quotedAmount === amount
    ? { chainId: account.chainId, tokenIn: token.address, amountIn: quotedAmount, router, pair, reverse }
    : undefined

  useEffect(() => {
    const timer = window.setTimeout(() => setQuotedAmount(amount), 300)
    return () => window.clearTimeout(timer)
  }, [amount])

  const quoteQuery = useQuery({
    queryKey: ['swap-quote', account.chainId, token?.address, router?.address, pair?.address, request?.amountIn.toString()],
    queryFn: request ? () => readSwapQuote(config, request) : skipToken,
    retry: false,
  })
  const { refetch: refetchQuote } = quoteQuery
  const refreshOnBlock = useCallback(() => {
    void refetchQuote({ cancelRefetch: false })
  }, [refetchQuote])
  useWatchBlockNumber({
    chainId: account.chain?.id,
    enabled: Boolean(request),
    onBlockNumber: refreshOnBlock,
  })

  const quote = request && !quoteQuery.isError ? quoteQuery.data : undefined
  const shownQuote = submission?.quote ?? review?.fresh ?? quote
  const qualifiesForReceipt = Boolean(request && shownQuote && isLargeSwap(request.amountIn, shownQuote.reserveIn))
  const invalidAmount = input.trim() !== '' && amount === undefined
  const hasPool = Boolean(token && toToken && router && pair)

  function changeInput(value: string) {
    setInput(value)
    setReview(undefined)
    setNotice('')
  }

  function changeSlippage(value: string, custom: boolean) {
    setSlippage(value)
    setCustomSlippage(custom)
    setReview(undefined)
    setNotice('')
  }

  async function runAction(action: 'approve' | 'swap') {
    if (
      activeAction || memoBusy || !account.address || !request || !shownQuote || slippageBps === undefined
      || fromBalance.data === undefined || fromBalance.data < request.amountIn || allowance.data === undefined
    ) return

    const wallet = account.address
    const identity = { chainId: request.chainId, account: wallet }
    setActiveAction(action)
    setNotice('')

    try {
      if (action === 'approve') {
        await transaction.mutateAsync({
          ...identity,
          label: `Approve ${from.symbol}`,
          contract: from.name,
          functionName: 'approve',
          args: [request.router.address, request.amountIn],
        })
      } else {
        let fresh
        try {
          fresh = await readSwapQuote(config, request)
        } catch (error) {
          setNotice(describeContractError(error, 'Could not refresh the quote. Try again.'))
          return
        }

        if (fresh.amountOut === 0n) {
          setNotice('This amount is too small to swap.')
          setReview(undefined)
          return
        }
        const terms = prepareSwap(shownQuote.amountOut, fresh, slippageBps)
        if (!terms) {
          setReview({ previous: shownQuote, fresh })
          return
        }

        setReview(undefined)
        setSubmission({ quote: fresh, minimum: terms.amountOutMin })
        receiptMemo.clearStatus()
        const sendMemo = memo.trim() !== '' && isLargeSwap(request.amountIn, fresh.reserveIn)
        await transaction.mutateAsync({
          ...identity,
          label: `Swap ${from.symbol} for ${to.symbol}`,
          contract: 'AMMRouter',
          functionName: 'swapTokens',
          args: [request.tokenIn, request.amountIn, terms.amountOutMin, wallet, terms.deadline],
          onBroadcast: sendMemo ? ({ hash, chainId }) => receiptMemo.begin(hash, memo, wallet, chainId) : undefined,
        })
        setMemo('')
        changeInput('')
      }
    } catch {
      // The shared transaction hook displays the failure and retains any submitted hash.
    } finally {
      setSubmission(undefined)
      setActiveAction(undefined)
    }
  }

  let action: { label: string; onClick?: () => void }
  if (activeAction) {
    action = { label: activeAction === 'approve' ? 'Approving…' : 'Swapping…' }
  } else if (memoBusy) {
    action = { label: 'Finishing receipt memo…' }
  } else if (account.isConnecting || account.isReconnecting) {
    action = { label: 'Connecting…' }
  } else if (!account.isConnected) {
    action = { label: 'Connect Wallet', onClick: openConnectModal }
  } else if (deployment.status === 'unsupported') {
    action = { label: 'Switch Network', onClick: openChainModal }
  } else if (deployment.status !== 'ready' || !hasPool) {
    action = { label: 'Swap unavailable' }
  } else if (invalidAmount) {
    action = { label: 'Enter a valid amount' }
  } else if (amount === undefined || amount === 0n) {
    action = { label: 'Enter an amount' }
  } else if (fromBalance.isError || allowance.isError) {
    action = { label: 'Retry wallet reads', onClick: () => { void Promise.all([fromBalance.refetch(), allowance.refetch()]) } }
  } else if (fromBalance.data === undefined || allowance.data === undefined) {
    action = { label: 'Reading wallet balances…' }
  } else if (amount > fromBalance.data) {
    action = { label: `Insufficient ${from.symbol} balance` }
  } else if (slippageBps === undefined) {
    action = { label: 'Enter valid slippage' }
  } else if (!request) {
    action = { label: 'Fetching quote…' }
  } else if (quoteQuery.isError && !review) {
    action = { label: 'Retry quote', onClick: () => { void quoteQuery.refetch() } }
  } else if (!shownQuote) {
    action = { label: 'Fetching quote…' }
  } else if (shownQuote.amountOut === 0n) {
    action = { label: 'Amount too small' }
  } else if (allowance.data < amount) {
    action = { label: `Approve ${from.symbol}`, onClick: () => { void runAction('approve') } }
  } else {
    action = { label: review ? 'Accept quote and swap' : 'Swap', onClick: () => { void runAction('swap') } }
  }

  const minimum = submission?.minimum ?? (shownQuote && slippageBps !== undefined
    ? minimumReceived(shownQuote.amountOut, slippageBps)
    : undefined)
  const impactTone = shownQuote && shownQuote.impactBps > 500n
    ? 'danger'
    : shownQuote && shownQuote.impactBps > 100n ? 'warning' : undefined
  const deploymentMessage = account.isConnected && (
    deployment.status === 'missing' || deployment.status === 'invalid'
      ? deployment.message
      : deployment.status === 'ready' && !hasPool ? 'This deployment is missing Swap contracts.' : ''
  )

  return (
    <div className="swap-layout">
      <section className="swap-card" aria-label="Swap tokens">
        <div className="swap-token">
          <div className="swap-token-meta">
            <label htmlFor="swap-amount">You pay</label>
            <span title={fromBalance.data === undefined ? undefined : formatTokenAmount(fromBalance.data)}>
              Balance: {showBalance(fromBalance.data)} {from.symbol}
            </span>
          </div>
          <div className="swap-token-value">
            <input
              id="swap-amount"
              inputMode="decimal"
              autoComplete="off"
              placeholder="0.0"
              aria-invalid={invalidAmount}
              value={input}
              disabled={Boolean(activeAction)}
              onChange={(event) => changeInput(event.currentTarget.value)}
            />
            <button
              type="button"
              className="swap-small"
              disabled={Boolean(activeAction) || fromBalance.data === undefined || fromBalance.data === 0n}
              onClick={() => changeInput(formatTokenAmount(fromBalance.data ?? 0n))}
            >
              MAX
            </button>
            <strong>{from.symbol}</strong>
          </div>
        </div>
        <button
          type="button"
          className="swap-small swap-reverse"
          aria-label="Reverse swap direction"
          disabled={Boolean(activeAction)}
          onClick={() => {
            setReverse(!reverse)
            setReview(undefined)
            setNotice('')
          }}
        >
          <span aria-hidden="true">⇅</span>
        </button>
        <div className="swap-token">
          <div className="swap-token-meta">
            <span id="swap-output-label">You receive (estimated)</span>
            <span title={toBalance.data === undefined ? undefined : formatTokenAmount(toBalance.data)}>
              Balance: {showBalance(toBalance.data)} {to.symbol}
            </span>
          </div>
          <div className="swap-token-value">
            <output aria-labelledby="swap-output-label" aria-live="off" title={shownQuote && formatTokenAmount(shownQuote.amountOut)}>
              {shownQuote ? displaySwapAmount(shownQuote.amountOut) : '—'}
            </output>
            <strong>{to.symbol}</strong>
          </div>
        </div>
        <div className="swap-memo">
          <div className="swap-token-meta">
            <label htmlFor="swap-memo">Receipt memo (optional)</label>
            <span aria-hidden="true">{memo.length}/{MEMO_LENGTH}</span>
          </div>
          <textarea
            id="swap-memo"
            value={memo}
            onChange={(event) => setMemo(event.currentTarget.value)}
            maxLength={MEMO_LENGTH}
            rows={2}
            disabled={Boolean(activeAction) || memoBusy}
            aria-describedby="swap-memo-help"
          />
          <p id="swap-memo-help">
            For qualifying swaps. You and authorized auditors can read the encrypted receipt.
            Sign promptly. The receipt service typically waits 10 seconds for the memo.
          </p>
          {qualifiesForReceipt && <p className="swap-notice" data-tone="warning">Large swap · receipt expected</p>}
          <div role="status">
            {receiptMemo.status && (
              <p className="swap-notice" data-tone={receiptMemo.status.phase === 'failed' ? 'warning' : undefined}>
                {receiptMemo.status.message}
              </p>
            )}
          </div>
        </div>
        <div role="status">
          {invalidAmount && <p className="swap-notice" data-tone="danger">Enter a positive decimal amount with up to 18 decimal places.</p>}
          {deploymentMessage && <p className="swap-notice" data-tone="warning">{deploymentMessage}</p>}
          {quoteQuery.isError && request && !review && (
            <p className="swap-notice" data-tone="warning">
              {describeContractError(quoteQuery.error, 'Could not fetch a quote. Check the RPC connection and pool liquidity.')}
            </p>
          )}
          {notice && <p className="swap-notice" data-tone="warning">{notice}</p>}
        </div>
        {review && (
          <div className="swap-review" role="alert">
            <strong>Price changed. Review the new quote.</strong>
            <p>{displaySwapAmount(review.previous.amountOut)} → {displaySwapAmount(review.fresh.amountOut)} {to.symbol}</p>
            <button type="button" className="swap-small" disabled={Boolean(activeAction)} onClick={() => setReview(undefined)}>
              Dismiss
            </button>
          </div>
        )}
        <button type="button" className="swap-action" disabled={!action.onClick} onClick={action.onClick}>
          {action.label}
        </button>
      </section>

      <section className="swap-card swap-details" aria-labelledby="quote-heading">
        <h2 id="quote-heading">Quote details</h2>
        <dl>
          <div>
            <dt>Rate</dt>
            <dd>{shownQuote ? `1 ${from.symbol} ≈ ${displaySwapAmount(shownQuote.rate)} ${to.symbol}` : '—'}</dd>
          </div>
          <div>
            <dt>Price impact</dt>
            <dd data-tone={impactTone}>{shownQuote ? `${formatTokenAmount(shownQuote.impactBps, 2)}%` : '—'}</dd>
          </div>
          <div>
            <dt>Fee{shownQuote && ` (${formatTokenAmount(shownQuote.feeBps, 2)}%)`}</dt>
            <dd title={shownQuote && formatTokenAmount(shownQuote.fee)}>
              {shownQuote ? `${displaySwapAmount(shownQuote.fee)} ${from.symbol}` : '—'}
            </dd>
          </div>
        </dl>
        <fieldset disabled={Boolean(activeAction)}>
          <legend>Slippage tolerance</legend>
          <div className="swap-presets">
            {slippagePresets.map((value) => (
              <button type="button" className="swap-small" key={value} aria-pressed={!customSlippage && slippage === value}
                onClick={() => changeSlippage(value, false)}
              >
                {value}%
              </button>
            ))}
            <button type="button" className="swap-small" aria-pressed={customSlippage}
              onClick={() => changeSlippage(slippage, true)}
            >
              Custom
            </button>
          </div>
          {customSlippage && (
            <label className="swap-custom">
              Custom slippage (%)
              <input inputMode="decimal" value={slippage} aria-invalid={slippageBps === undefined}
                onChange={(event) => changeSlippage(event.currentTarget.value, true)}
              />
            </label>
          )}
          {slippageBps === undefined && <p className="swap-notice" data-tone="danger">Enter 0 to 99.99% with up to two decimal places.</p>}
          {slippageBps !== undefined && slippageBps > 500n && (
            <p className="swap-notice" data-tone="warning">High slippage. You may receive significantly less than the quote.</p>
          )}
          <SandwichRisk tokenIn={token?.address} amountIn={amount} slippageBps={slippageBps}
            fromSymbol={from.symbol} toSymbol={to.symbol} onUseSafe={(percent) => changeSlippage(percent, true)}
          />
        </fieldset>
        <dl className="swap-minimum">
          <div>
            <dt>Minimum received</dt>
            <dd title={minimum === undefined ? undefined : formatTokenAmount(minimum)}>
              {minimum === undefined ? '—' : `${displaySwapAmount(minimum)} ${to.symbol}`}
            </dd>
          </div>
        </dl>
      </section>
    </div>
  )
}
