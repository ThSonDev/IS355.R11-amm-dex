import { useChainModal, useConnectModal } from '@rainbow-me/rainbowkit'
import { skipToken, useQuery } from '@tanstack/react-query'
import { useCallback, useState } from 'react'
import { useAccount, useConfig, useWatchBlockNumber } from 'wagmi'
import { getBlock } from 'wagmi/actions'
import { sepolia } from 'wagmi/chains'
import type { Address } from 'viem'
import { getContract, getDeployment } from '../lib/deployments.ts'
import { describeContractError } from '../lib/contractErrors.ts'
import { formatTokenAmount, parseTokenAmount } from '../lib/tokenAmounts.ts'
import { useContractTransaction } from '../lib/useContractTransaction.ts'
import { useTokenAllowance, useTokenBalance } from '../lib/useToken.ts'
import {
  displayLiquidityAmount, minimumAfterSlippage, previewDeposit, quoteCounterpart, readPoolAccounting, readPoolSnapshot,
  shareOfPool, underlyingAmounts,
} from './liquidity.ts'
import type { Amounts, PoolContracts } from './liquidity.ts'
import { PoolDashboard } from './PoolDashboard.tsx'
import { PoolFarm } from './PoolFarm.tsx'
import { PriceChart } from './PriceChart.tsx'
import { metrics, saveFeeBaseline } from './poolMetrics.ts'
import './PoolPage.css'

const percentages = [25, 50, 75, 100]
const slippageOptions = [{ value: 10n, label: '0.1%' }, { value: 50n, label: '0.5%' }, { value: 100n, label: '1%' }]
const tokenNames = ['TokenA', 'TokenB'] as const
const symbols = ['TKA', 'TKB'] as const

function parseAmount(input: string) {
  try {
    return parseTokenAmount(input)
  } catch {
    return undefined
  }
}

function Amount({ value, symbol }: { value?: bigint; symbol: string }) {
  return value === undefined ? '—' : (
    <span title={formatTokenAmount(value)}>{displayLiquidityAmount(value)} {symbol}</span>
  )
}

export function PoolPage() {
  const account = useAccount()
  const { openConnectModal } = useConnectModal()
  const { openChainModal } = useChainModal()
  const deployment = getDeployment(account.chainId)

  if (account.isConnecting || account.isReconnecting) return <p role="status">Connecting to your wallet…</p>
  if (!account.isConnected || !account.address) {
    return <section className="pool-card"><button className="pool-primary" onClick={openConnectModal} disabled={!openConnectModal}>Connect Wallet</button></section>
  }
  if (deployment.status === 'unsupported') {
    return <section className="pool-card"><button className="pool-primary" onClick={openChainModal} disabled={!openChainModal}>Switch Network</button></section>
  }
  if (deployment.status !== 'ready') return <p role="status" lang="vi">{deployment.message}</p>

  const { deployment: selected } = deployment
  const tokenA = getContract(selected, 'TokenA')
  const tokenB = getContract(selected, 'TokenB')
  const pair = getContract(selected, 'AMMPair')
  const router = getContract(selected, 'AMMRouter')
  const staking = getContract(selected, 'StakingRewards')
  const dex = getContract(selected, 'DEXToken')
  if (!tokenA || !tokenB || !pair || !router) return <p role="status">This deployment is missing liquidity contracts.</p>

  return (
    <LiquidityForm key={`${selected.chainId}:${account.address}`} chainId={selected.chainId}
      wallet={account.address} deployBlock={selected.deployBlock} contracts={{ tokenA, tokenB, pair, router }}
      staking={staking && dex ? staking.address : undefined}
    />
  )
}

function LiquidityForm({ chainId, wallet, deployBlock, contracts, staking }: {
  chainId: number
  wallet: Address
  deployBlock: number
  contracts: PoolContracts
  staking?: Address
}) {
  const [mode, setMode] = useState<'add' | 'remove'>('add')
  const [inputs, setInputs] = useState<[string, string]>(['', ''])
  const [edited, setEdited] = useState<0 | 1>(0)
  const [percent, setPercent] = useState(25)
  const [slippage, setSlippage] = useState(50n)
  const [working, setWorking] = useState(false)
  const [notice, setNotice] = useState('')

  const config = useConfig()
  const transaction = useContractTransaction()
  const { balance: walletA } = useTokenBalance('TokenA')
  const { balance: walletB } = useTokenBalance('TokenB')
  const { balance: walletLp } = useTokenBalance('AMMPair')
  const add = mode === 'add'
  const spender = contracts.router.address
  const { allowance: allowanceA } = useTokenAllowance('TokenA', add ? spender : undefined)
  const { allowance: allowanceB } = useTokenAllowance('TokenB', add ? spender : undefined)
  const { allowance: allowanceLp } = useTokenAllowance('AMMPair', add ? undefined : spender)
  const poolQuery = useQuery({
    queryKey: ['liquidity-pool', chainId, contracts.pair.address],
    queryFn: () => readPoolSnapshot(config, chainId, contracts),
    retry: false,
  })
  const { refetch: refreshPool } = poolQuery
  const refreshOnBlock = useCallback(() => { void refreshPool({ cancelRefetch: false }) }, [refreshPool])
  useWatchBlockNumber({ chainId, onBlockNumber: refreshOnBlock })

  const pool = poolQuery.isError ? undefined : poolQuery.data
  const [reserveA, reserveB] = pool?.reserves ?? [0n, 0n]
  const empty = Boolean(pool && reserveA === 0n && reserveB === 0n && pool.supply === 0n)
  const ratioReady = reserveA > 0n && reserveB > 0n
  const entered = parseAmount(inputs[edited])
  const quoteQuery = useQuery({
    queryKey: ['liquidity-ratio', chainId, spender, edited, entered?.toString(), reserveA.toString(), reserveB.toString()],
    queryFn: add && ratioReady && entered !== undefined && entered > 0n
      ? () => quoteCounterpart(config, chainId, contracts.router, entered, edited === 0 ? [reserveA, reserveB] : [reserveB, reserveA])
      : skipToken,
    retry: false,
  })
  const quoted = quoteQuery.isError ? undefined : quoteQuery.data
  const desired = empty ? inputs.map(parseAmount) : edited === 0 ? [entered, quoted] : [quoted, entered]
  const deposit = pool && desired[0] !== undefined && desired[1] !== undefined && walletLp.data !== undefined
    ? previewDeposit(pool, [desired[0], desired[1]], walletLp.data)
    : undefined
  const lpToRemove = (walletLp.data ?? 0n) * BigInt(percent) / 100n
  const withdrawal = pool && lpToRemove > 0n ? underlyingAmounts(pool, lpToRemove + pool.heldLp) : undefined
  const position = pool && walletLp.data !== undefined ? underlyingAmounts(pool, walletLp.data) : undefined
  const share = pool && walletLp.data !== undefined ? shareOfPool(walletLp.data, pool) : undefined
  const preview: Amounts | undefined = add ? deposit?.amounts : withdrawal
  const protectedAmounts = preview?.map((amount) => minimumAfterSlippage(amount, slippage))

  const effectiveInputs = inputs.map((value, index) => {
    if (empty || index === edited) return value
    return quoted === undefined ? '' : formatTokenAmount(quoted)
  })
  const invalidInput = effectiveInputs.some((value) => value.trim() && parseAmount(value) === undefined)

  async function approve(name: string, symbol: string, amount: bigint) {
    await transaction.mutateAsync({
      account: wallet, chainId, label: `Approve ${symbol}`,
      contract: name, functionName: 'approve', args: [spender, amount],
    })
  }

  async function submit() {
    if (!protectedAmounts || (add && !deposit)) return
    const block = await getBlock(config, { chainId, blockTag: 'latest' })
    const deadline = block.timestamp + 20n * 60n
    const [minA, minB] = protectedAmounts
    const args = add
      ? [desired[0], desired[1], minA, minB, wallet, deadline]
      : [lpToRemove, minA, minB, wallet, deadline]
    const receipt = await transaction.mutateAsync({
      account: wallet, chainId, label: add ? 'Add liquidity' : 'Remove liquidity',
      contract: 'AMMRouter', functionName: add ? 'addLiquidity' : 'removeLiquidity', args,
    })
    if (add) {
      setInputs(['', ''])
      if (chainId === sepolia.id) {
        try {
          const accounting = await readPoolAccounting(config, chainId, contracts.pair, receipt.blockNumber)
          const fees = metrics(accounting).feesInB
          if (fees !== undefined) saveFeeBaseline(chainId, contracts.pair.address, wallet, fees)
        } catch {
          // The deposit is confirmed. The fee estimate can remain unavailable.
        }
      }
    }
  }

  async function run(action: () => Promise<unknown>) {
    if (working) return
    setWorking(true)
    setNotice('')
    try {
      await action()
    } catch (error) {
      setNotice(transactionError(error))
    } finally {
      await refreshPool()
      setWorking(false)
    }
  }

  let action: { label: string; run?: () => Promise<unknown> }
  if (working) action = { label: 'Processing…' }
  else if (poolQuery.isError) action = { label: 'Retry pool read', run: refreshPool }
  else if (!pool) action = { label: 'Reading pool…' }
  else if (add && !empty && !ratioReady) action = { label: 'Pool ratio unavailable' }
  else if (walletLp.isError || (add && (walletA.isError || walletB.isError || allowanceA.isError || allowanceB.isError))
    || (!add && allowanceLp.isError)) {
    action = {
      label: 'Retry wallet reads',
      run: () => Promise.all(add
        ? [walletLp.refetch(), walletA.refetch(), walletB.refetch(), allowanceA.refetch(), allowanceB.refetch()]
        : [walletLp.refetch(), allowanceLp.refetch()]),
    }
  } else if (walletLp.data === undefined) action = { label: 'Reading LP balance…' }
  else if (add) {
    if (invalidInput) action = { label: 'Enter a valid amount' }
    else if (!entered || (empty && !parseAmount(inputs[edited === 0 ? 1 : 0]))) action = { label: 'Enter amounts' }
    else if (quoteQuery.isError) action = { label: 'Retry ratio quote', run: () => quoteQuery.refetch() }
    else if (ratioReady && quoted === undefined) action = { label: 'Reading pool ratio…' }
    else if (!deposit) action = { label: 'Amount too small to mint LP' }
    else if (walletA.data === undefined || walletB.data === undefined || allowanceA.data === undefined || allowanceB.data === undefined) {
      action = { label: 'Reading wallet balances…' }
    } else if (walletA.data < deposit.amounts[0] || walletB.data < deposit.amounts[1]) {
      action = { label: 'Insufficient token balance' }
    } else if (allowanceA.data < deposit.amounts[0]) {
      action = { label: 'Approve TKA', run: () => approve('TokenA', 'TKA', deposit.amounts[0]) }
    } else if (allowanceB.data < deposit.amounts[1]) {
      action = { label: 'Approve TKB', run: () => approve('TokenB', 'TKB', deposit.amounts[1]) }
    } else action = { label: 'Add liquidity', run: submit }
  } else if (walletLp.data === 0n) action = { label: 'No LP to remove' }
  else if (!withdrawal || withdrawal.some((amount) => amount === 0n)) action = { label: 'Amount too small to remove' }
  else if (allowanceLp.data === undefined) action = { label: 'Reading LP allowance…' }
  else if (allowanceLp.data < lpToRemove) action = { label: 'Approve LP', run: () => approve('AMMPair', 'LP', lpToRemove) }
  else action = { label: 'Remove liquidity', run: submit }

  return (
    <div className="pool-layout">
      <section className="pool-card" aria-labelledby="liquidity-heading">
        <h2 id="liquidity-heading">Manage liquidity</h2>
        <div className="pool-options" role="group" aria-label="Liquidity action">
          {(['add', 'remove'] as const).map((value) => (
            <button type="button" key={value} aria-pressed={mode === value} disabled={working}
              onClick={() => { setMode(value); setNotice('') }}>
              {value === 'add' ? 'Add' : 'Remove'}
            </button>
          ))}
        </div>
        {add ? (
          <>
            {empty && <p className="pool-note">Enter both amounts to set the initial ratio.</p>}
            <div className="pool-inputs">
              {tokenNames.map((name, index) => (
                <label key={name} className="pool-field">
                  <span>{symbols[index]} amount</span>
                  <input inputMode="decimal" placeholder="0.0" autoComplete="off" disabled={working}
                    value={effectiveInputs[index]}
                    aria-invalid={Boolean(effectiveInputs[index].trim() && parseAmount(effectiveInputs[index]) === undefined)}
                    onChange={(event) => {
                      const value = event.currentTarget.value
                      const next: [string, string] = [effectiveInputs[0], effectiveInputs[1]]
                      next[index] = value
                      setInputs(next)
                      setEdited(index === 0 ? 0 : 1)
                      setNotice('')
                    }}
                  />
                  <small>Balance: <Amount value={index === 0 ? walletA.data : walletB.data} symbol={symbols[index]} /></small>
                </label>
              ))}
            </div>
          </>
        ) : (
          <div className="pool-removal">
            <label htmlFor="lp-percentage">LP to remove <output htmlFor="lp-percentage">{percent}%</output></label>
            <input id="lp-percentage" type="range" min="25" max="100" step="25" value={percent} disabled={working}
              onChange={(event) => { setPercent(event.currentTarget.valueAsNumber); setNotice('') }}
            />
            <div className="pool-options" role="group" aria-label="LP percentage presets">
              {percentages.map((value) => (
                <button type="button" key={value} aria-pressed={value === percent} disabled={working}
                  onClick={() => { setPercent(value); setNotice('') }}>{value}%</button>
              ))}
            </div>
          </div>
        )}
        <dl className="pool-values">
          {add ? (
            <>
              <div><dt>Estimated LP received</dt><dd><Amount value={deposit?.liquidity} symbol="LP" /></dd></div>
              <div><dt>Estimated share after deposit</dt><dd>{deposit ? `${formatTokenAmount(deposit.share, 2)}%` : '—'}</dd></div>
              <div><dt>Estimated deposit</dt><dd><Amount value={preview?.[0]} symbol="TKA" /> / <Amount value={preview?.[1]} symbol="TKB" /></dd></div>
            </>
          ) : (
            <>
              <div><dt>LP to burn</dt><dd><Amount value={walletLp.data === undefined ? undefined : lpToRemove} symbol="LP" /></dd></div>
              <div><dt>Estimated TKA received</dt><dd><Amount value={withdrawal?.[0]} symbol="TKA" /></dd></div>
              <div><dt>Estimated TKB received</dt><dd><Amount value={withdrawal?.[1]} symbol="TKB" /></dd></div>
            </>
          )}
        </dl>
        <label className="pool-slippage">Slippage tolerance
          <select value={slippage.toString()} disabled={working} onChange={(event) => { setSlippage(BigInt(event.currentTarget.value)); setNotice('') }}>
            {slippageOptions.map(({ value, label }) => <option key={label} value={value.toString()}>{label}</option>)}
          </select>
        </label>
        <dl className="pool-values pool-minimums">
          <div><dt>Minimum TKA</dt><dd><Amount value={protectedAmounts?.[0]} symbol="TKA" /></dd></div>
          <div><dt>Minimum TKB</dt><dd><Amount value={protectedAmounts?.[1]} symbol="TKB" /></dd></div>
        </dl>
        {notice && <p role="alert" className="pool-error">{notice}</p>}
        <button type="button" className="pool-primary" disabled={!action.run}
          onClick={() => { if (action.run) void run(action.run) }}>{action.label}</button>
      </section>
      <section className="pool-card" aria-labelledby="lp-heading">
        <h2 id="lp-heading">Your position</h2>
        <dl className="pool-values">
          <div><dt>Wallet LP balance</dt><dd><Amount value={walletLp.data} symbol="LP" /></dd></div>
          <div><dt>Pool share</dt><dd>{share === undefined ? '—' : `${formatTokenAmount(share, 2)}%`}</dd></div>
          <div><dt>Underlying TKA</dt><dd><Amount value={position?.[0]} symbol="TKA" /></dd></div>
          <div><dt>Underlying TKB</dt><dd><Amount value={position?.[1]} symbol="TKB" /></dd></div>
        </dl>
      </section>
      {pool && (
        <PoolDashboard chainId={chainId} pair={contracts.pair} deployBlock={deployBlock}
          wallet={wallet} liquidity={walletLp.data} snapshot={pool}
        />
      )}
      {pool && <PriceChart chainId={chainId} pair={contracts.pair} deployBlock={deployBlock} snapshot={pool} />}
      {staking ? <PoolFarm chainId={chainId} wallet={wallet} staking={staking} /> : (
        <section className="pool-card pool-farm" aria-labelledby="unavailable-farm-heading">
          <h2 id="unavailable-farm-heading">Farm</h2>
          <p>Farm contracts are unavailable on this deployment.</p>
        </section>
      )}
    </div>
  )
}

function transactionError(error: unknown) {
  if (error instanceof Error && error.constructor === Error && error.cause !== undefined) return error.message
  return describeContractError(error, 'Could not complete the action. Check the pool and try again.')
}
