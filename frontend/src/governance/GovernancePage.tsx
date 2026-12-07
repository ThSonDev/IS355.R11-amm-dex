import { useChainModal, useConnectModal } from '@rainbow-me/rainbowkit'
import { useQuery } from '@tanstack/react-query'
import { useCallback, useState } from 'react'
import type { Address } from 'viem'
import { useAccount, useConfig, useWatchBlockNumber } from 'wagmi'
import { signMessage } from 'wagmi/actions'
import { anvil } from 'wagmi/chains'
import { ApiError, apiFetch, describeApiError, signAuth } from '../lib/auth.ts'
import { describeContractError } from '../lib/contractErrors.ts'
import type { ContractTransaction } from '../lib/contractTransaction.ts'
import { getContract, getDeployment } from '../lib/deployments.ts'
import { useContractTransaction } from '../lib/useContractTransaction.ts'
import { displayLiquidityAmount } from '../pool/liquidity.ts'
import {
  blockTiming, buildDescription, formatBps, gatewayUrl, looksLikeCid, readGovernance, readProposals, setFeeCalldata,
} from './governance.ts'
import type { GovernanceContracts, GovernanceSnapshot, Proposal, Support } from './governance.ts'
import '../pool/PoolPage.css'
import './GovernancePage.css'

type Action = ContractTransaction & { label: string }

function Dex({ value }: { value?: bigint }) {
  return value === undefined ? '—' : <span>{displayLiquidityAmount(value)} DEX</span>
}

function shortAddress(address: Address) {
  return `${address.slice(0, 6)}…${address.slice(-4)}`
}

export function GovernancePage() {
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
  const governor = getContract(selected, 'DEXGovernor')
  const token = getContract(selected, 'DEXToken')
  const pair = getContract(selected, 'AMMPair')
  const timelock = getContract(selected, 'Timelock')
  if (!governor || !token || !pair || !timelock) return <p role="status">This deployment is missing governance contracts.</p>

  return (
    <GovernanceBoard key={`${selected.chainId}:${account.address}`} chainId={selected.chainId} wallet={account.address}
      deployBlock={BigInt(selected.deployBlock)}
      contracts={{ governor: governor.address, token: token.address, pair: pair.address, timelock: timelock.address }}
    />
  )
}

function GovernanceBoard({ chainId, wallet, deployBlock, contracts }: {
  chainId: number
  wallet: Address
  deployBlock: bigint
  contracts: GovernanceContracts
}) {
  const config = useConfig()
  const transaction = useContractTransaction()
  const [working, setWorking] = useState(false)
  const [notice, setNotice] = useState('')

  const infoQuery = useQuery({
    queryKey: ['governance-info', chainId, contracts.governor, wallet],
    queryFn: () => readGovernance(config, chainId, contracts, wallet),
    retry: false,
  })
  const proposalsQuery = useQuery({
    queryKey: ['governance-proposals', chainId, contracts.governor, wallet],
    queryFn: () => readProposals(config, chainId, contracts, deployBlock, wallet),
    retry: false,
  })
  const { refetch: refreshInfo } = infoQuery
  const { refetch: refreshProposals } = proposalsQuery
  const refresh = useCallback(async () => {
    await Promise.all([refreshInfo({ cancelRefetch: false }), refreshProposals({ cancelRefetch: false })])
  }, [refreshInfo, refreshProposals])
  // State, tallies and the Timelock ETA change with every block, so re-read on each one.
  useWatchBlockNumber({ chainId, onBlockNumber: () => { void refresh() } })

  const info = infoQuery.isError ? undefined : infoQuery.data

  /** Send one transaction through the shared hook (simulate, sign, wait, toast); returns true on success. */
  async function run(action: Action) {
    if (working) return false
    setWorking(true)
    setNotice('')
    try {
      await transaction.mutateAsync({ ...action, chainId, account: wallet })
      return true
    } catch (error) {
      setNotice(transactionError(error))
      return false
    } finally {
      try {
        await refresh()
      } finally {
        setWorking(false)
      }
    }
  }

  return (
    <div className="governance-layout">
      {infoQuery.isError && (
        <p role="alert" className="pool-error">
          Could not read governance contracts. <button type="button" className="governance-link" onClick={() => { void refresh() }}>Retry</button>
        </p>
      )}
      {notice && <p role="alert" className="pool-error">{notice}</p>}
      <VotingPower info={info} wallet={wallet} working={working} run={run} />
      <ProposeForm info={info} pair={contracts.pair} chainId={chainId} working={working} run={run} />
      {chainId === anvil.id && (
        <p className="pool-note governance-hint">
          Local chain: voting delay and period are counted in blocks and the Timelock delay in seconds.
          Move time forward with <code>scripts/chain.sh mine &lt;N&gt;</code> or <code>scripts/chain.sh skip &lt;seconds&gt;</code>.
        </p>
      )}
      <section className="pool-card governance-proposals" aria-labelledby="governance-proposals-heading">
        <h2 id="governance-proposals-heading">Proposals</h2>
        {proposalsQuery.isError ? (
          <p role="alert" className="pool-error">
            Could not read proposals. <button type="button" className="governance-link" onClick={() => { void refreshProposals() }}>Retry</button>
          </p>
        ) : !proposalsQuery.data || !info ? (
          <p role="status">Reading proposals…</p>
        ) : proposalsQuery.data.length === 0 ? (
          <p className="pool-note">No proposals yet.</p>
        ) : (
          <ol className="governance-list">
            {proposalsQuery.data.map((proposal) => (
              <li key={proposal.id.toString()}>
                <ProposalCard proposal={proposal} info={info} working={working} run={run} />
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  )
}

function VotingPower({ info, wallet, working, run }: {
  info?: GovernanceSnapshot
  wallet: Address
  working: boolean
  run: (action: Action) => Promise<boolean>
}) {
  const delegated = info && info.delegatee.toLowerCase() === wallet.toLowerCase()
  const zero = '0x0000000000000000000000000000000000000000'
  return (
    <section className="pool-card" aria-labelledby="governance-power-heading">
      <h2 id="governance-power-heading">Voting power</h2>
      <dl className="pool-values governance-values">
        <div><dt>DEX balance</dt><dd><Dex value={info?.balance} /></dd></div>
        <div><dt>Votes</dt><dd><Dex value={info?.votes} /></dd></div>
        <div><dt>Delegated to</dt><dd>{!info ? '—' : info.delegatee === zero ? 'Nobody'
          : delegated ? 'Yourself' : shortAddress(info.delegatee)}</dd></div>
        <div><dt>Proposal threshold</dt><dd><Dex value={info?.threshold} /></dd></div>
        <div><dt>Quorum (For + Abstain)</dt><dd><Dex value={info?.quorum} /></dd></div>
        <div><dt>Current swap fee</dt><dd>{info ? formatBps(info.feeBps) : '—'}</dd></div>
      </dl>
      {info && !delegated && (
        <>
          <p className="pool-note">
            DEX only counts as votes after it is delegated. Activate once; later DEX you receive is counted automatically.
          </p>
          <button type="button" className="pool-primary" disabled={working || info.balance === 0n}
            onClick={() => { void run({ label: 'Activate voting power', contract: 'DEXToken', functionName: 'delegate', args: [wallet] }) }}>
            {info.balance === 0n ? 'No DEX to activate' : 'Activate voting power'}
          </button>
        </>
      )}
      {info && delegated && (
        <p className="pool-note">Votes count from the block a proposal is created, so delegate before a proposal you want to vote on.</p>
      )}
    </section>
  )
}

const MAX_PDF_BYTES = 5 * 1024 * 1024
const uploadErrors: Record<number, string> = {
  403: 'Không đủ phiếu bầu (not enough votes): cần đạt ngưỡng đề xuất để tải PDF lên.',
  413: 'File vượt quá 5 MiB.',
  415: 'Chỉ nhận file PDF.',
}

function ProposeForm({ info, pair, chainId, working, run }: {
  info?: GovernanceSnapshot
  pair: Address
  chainId: number
  working: boolean
  run: (action: Action) => Promise<boolean>
}) {
  const [title, setTitle] = useState('')
  const [fee, setFee] = useState('')
  const [cid, setCid] = useState('')
  const config = useConfig()
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')

  /** Hash the PDF, have the wallet sign that hash, upload it, and put the returned CID in the field below. */
  async function upload(file: File) {
    setUploadError('')
    if (file.size > MAX_PDF_BYTES) return setUploadError(uploadErrors[413])
    setUploading(true)
    try {
      const bytes = await file.arrayBuffer()
      const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))
      const subject = `sha256:${Array.from(digest, (byte) => byte.toString(16).padStart(2, '0')).join('')}`
      const auth = await signAuth((message) => signMessage(config, { message }), 'proposal-upload', chainId, subject)
      const form = new FormData()
      form.append('file', file)
      for (const [key, value] of Object.entries(auth)) form.append(key, value)
      setCid((await apiFetch<{ cid: string }>('/proposals/upload', { method: 'POST', body: form })).cid)
    } catch (e) {
      setUploadError(e instanceof ApiError ? describeApiError(e, uploadErrors)
        : describeContractError(e, 'Không thể tải PDF lên. Bạn vẫn có thể dán CID thủ công.'))
    } finally {
      setUploading(false)
    }
  }

  const feeNumber = /^\d+$/.test(fee.trim()) ? Number(fee.trim()) : undefined
  const feeInvalid = fee.trim() !== '' && (feeNumber === undefined || (info !== undefined && feeNumber > info.maxFeeBps))
  const cidInvalid = cid.trim() !== '' && !looksLikeCid(cid)
  const canPropose = info !== undefined && info.votes >= info.threshold

  let label = 'Create proposal'
  let ready = false
  if (working) label = 'Processing…'
  else if (!info) label = 'Reading governance…'
  else if (!canPropose) label = 'Not enough votes to propose'
  else if (!title.trim()) label = 'Enter a title'
  else if (feeNumber === undefined || feeInvalid) label = 'Enter a valid fee'
  else if (!cid.trim() || cidInvalid) label = 'Enter the PDF CID'
  else ready = true

  async function submit() {
    if (!ready || feeNumber === undefined) return
    const ok = await run({
      label: 'Create proposal',
      contract: 'DEXGovernor',
      functionName: 'propose',
      args: [[pair], [0n], [setFeeCalldata(feeNumber)], buildDescription(title, cid)],
    })
    if (ok) {
      setTitle('')
      setFee('')
      setCid('')
    }
  }

  return (
    <section className="pool-card" aria-labelledby="governance-propose-heading">
      <h2 id="governance-propose-heading">New fee proposal</h2>
      {info && !canPropose && (
        <p className="pool-note">
          Creating a proposal needs at least <Dex value={info.threshold} /> in votes. You have <Dex value={info.votes} />.
        </p>
      )}
      <form className="governance-form" onSubmit={(event) => { event.preventDefault(); void submit() }}>
        <label className="pool-field governance-text">
          <span>Title</span>
          <input autoComplete="off" maxLength={120} placeholder="Lower swap fee to 0.25%" value={title}
            disabled={working || !canPropose} onChange={(event) => setTitle(event.currentTarget.value)} />
        </label>
        <label className="pool-field">
          <span>New fee (basis points)</span>
          <input inputMode="numeric" autoComplete="off" placeholder={info ? String(info.feeBps) : '30'} value={fee}
            disabled={working || !canPropose} aria-invalid={feeInvalid} onChange={(event) => setFee(event.currentTarget.value)} />
          <small>
            {feeNumber !== undefined && !feeInvalid ? `= ${formatBps(feeNumber)}` : '1 bps = 0.01%'}
            {info && ` · max ${info.maxFeeBps} bps (${formatBps(info.maxFeeBps)})`}
            {info && feeNumber !== undefined && feeNumber === info.feeBps && ' · same as current fee'}
          </small>
        </label>
        <label className="pool-field governance-text">
          <span>Proposal PDF</span>
          <input type="file" accept="application/pdf,.pdf" disabled={working || uploading}
            onChange={(event) => {
              const file = event.currentTarget.files?.[0]
              event.currentTarget.value = ''
              if (file) void upload(file)
            }} />
          <small>{uploading ? 'Đang ký và tải lên IPFS…' : 'Chọn PDF (tối đa 5 MiB): ví ký mã băm, backend đưa lên IPFS và điền CID bên dưới.'}</small>
          {uploadError && <small role="alert" className="pool-error">{uploadError}</small>}
        </label>
        <label className="pool-field governance-text">
          <span>Proposal PDF CID</span>
          <input autoComplete="off" spellCheck={false} placeholder="Qm… or bafy…" value={cid}
            disabled={working || !canPropose} aria-invalid={cidInvalid} onChange={(event) => setCid(event.currentTarget.value)} />
          <small>
            Or paste a CID manually (<code>ipfs add proposal.pdf</code>), e.g. when no backend is running.
            {looksLikeCid(cid) && <> <a href={gatewayUrl(cid.trim())} target="_blank" rel="noreferrer">Open PDF</a></>}
          </small>
        </label>
        <button type="submit" className="pool-primary" disabled={!ready || working}>{label}</button>
      </form>
    </section>
  )
}

const supportLabels: { value: Support; label: string }[] = [
  { value: 1, label: 'For' },
  { value: 0, label: 'Against' },
  { value: 2, label: 'Abstain' },
]

function ProposalCard({ proposal, info, working, run }: {
  proposal: Proposal
  info: GovernanceSnapshot
  working: boolean
  run: (action: Action) => Promise<boolean>
}) {
  const operation = [proposal.targets, proposal.values, proposal.calldatas, proposal.descriptionHash] as const
  const total = proposal.votes.for + proposal.votes.against + proposal.votes.abstain
  const executableIn = proposal.eta > info.timestamp ? proposal.eta - info.timestamp : 0n

  return (
    <article className="governance-proposal" aria-labelledby={`proposal-${proposal.id}`}>
      <header>
        <h3 id={`proposal-${proposal.id}`}>{proposal.title}</h3>
        <span className={`governance-state state-${proposal.state.toLowerCase()}`}>{proposal.state}</span>
      </header>
      <dl className="pool-values governance-values">
        <div><dt>Proposed fee</dt><dd>{proposal.newFeeBps === undefined ? 'Not a fee change'
          : `${formatBps(proposal.newFeeBps)} (${proposal.newFeeBps} bps)`}</dd></div>
        <div><dt>Document</dt><dd>{proposal.cid
          ? <a href={gatewayUrl(proposal.cid)} target="_blank" rel="noreferrer">PDF on IPFS</a> : '—'}</dd></div>
        <div><dt>Proposer</dt><dd title={proposal.proposer}>{shortAddress(proposal.proposer)}</dd></div>
        <div><dt>Timing</dt><dd>{blockTiming(proposal, info.blockNumber)}</dd></div>
      </dl>
      <div className="governance-tally" aria-label="Votes">
        {(['for', 'against', 'abstain'] as const).map((key) => (
          <div key={key} className={`tally-${key}`}>
            <span>{key[0].toUpperCase() + key.slice(1)}</span>
            <strong><Dex value={proposal.votes[key]} /></strong>
            <meter min={0} max={1} value={total === 0n ? 0 : Number(proposal.votes[key] * 10_000n / total) / 10_000} />
          </div>
        ))}
      </div>

      {proposal.state === 'Active' && (proposal.hasVoted ? (
        <p className="pool-note">You already voted on this proposal.</p>
      ) : (
        <div className="pool-options governance-actions" role="group" aria-label="Cast vote">
          {supportLabels.map(({ value, label }) => (
            <button key={value} type="button" disabled={working}
              onClick={() => { void run({ label: `Vote ${label}`, contract: 'DEXGovernor', functionName: 'castVote', args: [proposal.id, value] }) }}>
              Vote {label}
            </button>
          ))}
        </div>
      ))}
      {proposal.state === 'Succeeded' && (
        <div className="pool-options governance-actions">
          <button type="button" disabled={working}
            onClick={() => { void run({ label: 'Queue proposal', contract: 'DEXGovernor', functionName: 'queue', args: operation }) }}>
            Queue in Timelock
          </button>
        </div>
      )}
      {proposal.state === 'Queued' && (
        <div className="pool-options governance-actions">
          <button type="button" disabled={working || executableIn > 0n}
            onClick={() => { void run({ label: 'Execute proposal', contract: 'DEXGovernor', functionName: 'execute', args: operation }) }}>
            {executableIn > 0n ? `Executable in ${executableIn}s (chain time)` : 'Execute'}
          </button>
        </div>
      )}
      {proposal.state === 'Executed' && proposal.newFeeBps !== undefined && (
        <p className="pool-note">Executed. The pool fee is now {formatBps(info.feeBps)}.</p>
      )}
    </article>
  )
}

function transactionError(error: unknown) {
  // useContractTransaction already turns contract errors into a message and wraps them in a plain Error.
  if (error instanceof Error && error.constructor === Error && error.cause !== undefined) return error.message
  return describeContractError(error, 'Không thể hoàn tất thao tác. Hãy thử lại.')
}
