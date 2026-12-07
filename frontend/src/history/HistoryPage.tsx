import { useChainModal, useConnectModal } from '@rainbow-me/rainbowkit'
import { useQuery } from '@tanstack/react-query'
import { useEffect, useMemo, useState } from 'react'
import type { Address, Hash } from 'viem'
import { useAccount, useConfig, useWatchBlockNumber } from 'wagmi'
import { sepolia } from 'wagmi/chains'
import { gatewayUrl } from '../governance/governance.ts'
import { ApiError, describeApiError } from '../lib/auth.ts'
import { describeContractError } from '../lib/contractErrors.ts'
import { getContract, getDeployment } from '../lib/deployments.ts'
import type { Deployment } from '../lib/deployments.ts'
import { formatAmount, openReceipt, readSwaps, receiptErrors } from './history.ts'
import type { OpenedReceipt, SwapRow } from './history.ts'
import '../pool/PoolPage.css'
import '../governance/GovernancePage.css'
import './HistoryPage.css'

const explorer = (chainId: number, path: string) => (chainId === sepolia.id ? `https://sepolia.etherscan.io/${path}` : undefined)
const short = (hash: string) => `${hash.slice(0, 10)}…${hash.slice(-6)}`
const AMOUNT_KEYS = new Set(['amountIn', 'amountOut', 'feeAmount', 'reserveInBefore', 'reserveOutBefore', 'reserveInAfter', 'reserveOutAfter'])

export function HistoryPage() {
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
  return <HistoryBoard key={`${deployment.deployment.chainId}:${account.address}`} deployment={deployment.deployment} wallet={account.address} />
}

function HistoryBoard({ deployment, wallet }: { deployment: Deployment; wallet: Address }) {
  const config = useConfig()
  const chainId = deployment.chainId
  const registry = getContract(deployment, 'DEXRegistry')
  const [busy, setBusy] = useState<string>()
  const [error, setError] = useState('')
  const [opened, setOpened] = useState<OpenedReceipt>()
  const [auditHash, setAuditHash] = useState('')

  const swaps = useQuery({
    queryKey: ['history-swaps', chainId, wallet],
    queryFn: () => readSwaps(config, deployment, wallet),
    retry: false,
  })
  // Attaching a receipt is a transaction, so re-reading on each block turns "Đang tạo…" into the link.
  const { refetch } = swaps
  useWatchBlockNumber({ chainId, onBlockNumber: () => { void refetch({ cancelRefetch: false }) } })

  async function view(hash: Hash, auditor: boolean) {
    if (busy) return
    setBusy(hash.toLowerCase())
    setError('')
    try {
      setOpened(await openReceipt(config, chainId, hash))
    } catch (e) {
      setOpened(undefined)
      setError(e instanceof ApiError ? describeApiError(e, receiptErrors(auditor))
        : describeContractError(e, e instanceof Error ? e.message : 'Không thể xem phiếu. Hãy thử lại.'))
    } finally {
      setBusy(undefined)
    }
  }

  const auditValid = /^0x[0-9a-fA-F]{64}$/.test(auditHash.trim())

  return (
    <div className="history-layout">
      {error && <p role="alert" className="pool-error">{error}</p>}

      <section className="pool-card" aria-labelledby="history-swaps-heading">
        <h2 id="history-swaps-heading">Your swaps</h2>
        {swaps.isError ? (
          <p role="alert" className="pool-error">
            Could not read swaps. <button type="button" className="governance-link" onClick={() => { void refetch() }}>Retry</button>
          </p>
        ) : !swaps.data ? (
          <p role="status">Reading swaps…</p>
        ) : swaps.data.length === 0 ? (
          <p className="pool-note">No swaps from this wallet yet.</p>
        ) : (
          <div className="history-scroll">
            <table className="history-table">
              <thead>
                <tr><th>Time</th><th>Direction</th><th>Amounts</th><th>Price</th><th>Tx</th><th>Receipt</th></tr>
              </thead>
              <tbody>
                {swaps.data.map((row) => (
                  <SwapLine key={row.txHash} row={row} chainId={chainId} busy={busy} onView={() => { void view(row.txHash, false) }} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="pool-card" aria-labelledby="history-audit-heading">
        <h2 id="history-audit-heading">Auditor mode</h2>
        <p className="pool-note">Enter any transaction hash. The backend checks on chain that this wallet holds AUDITOR_ROLE.</p>
        <form className="history-audit" onSubmit={(event) => { event.preventDefault(); if (auditValid) void view(auditHash.trim() as Hash, true) }}>
          <input aria-label="Transaction hash" autoComplete="off" spellCheck={false} placeholder="0x… (66 characters)"
            value={auditHash} aria-invalid={auditHash.trim() !== '' && !auditValid} onChange={(event) => setAuditHash(event.currentTarget.value)} />
          <button type="submit" className="pool-primary" disabled={!auditValid || busy !== undefined}>
            {busy !== undefined && busy === auditHash.trim().toLowerCase() ? 'Đang xử lý…' : 'Xem phiếu'}
          </button>
        </form>
      </section>

      {opened && <ReceiptCard opened={opened} chainId={chainId} registry={registry?.address} />}
    </div>
  )
}

function SwapLine({ row, chainId, busy, onView }: { row: SwapRow; chainId: number; busy?: string; onView: () => void }) {
  const link = explorer(chainId, `tx/${row.txHash}`)
  return (
    <tr>
      <td>{row.timestamp ? new Date(row.timestamp * 1000).toLocaleString() : '—'}</td>
      <td>{row.direction}</td>
      <td>{formatAmount(row.amountIn)} → {formatAmount(row.amountOut)}</td>
      <td>{formatAmount(row.price)}</td>
      <td title={row.txHash}>{link ? <a href={link} target="_blank" rel="noreferrer">{short(row.txHash)}</a> : short(row.txHash)}</td>
      <td>
        {row.cid ? (
          <span className="history-receipt">
            <a href={gatewayUrl(row.cid)} target="_blank" rel="noreferrer">Xem file gốc</a>
            <button type="button" disabled={busy !== undefined} onClick={onView}>{busy === row.txHash.toLowerCase() ? 'Đang xử lý…' : 'Xem phiếu'}</button>
          </span>
        ) : row.large ? 'Đang tạo…' : '—'}
      </td>
    </tr>
  )
}

function formatField(key: string, value: unknown) {
  if (AMOUNT_KEYS.has(key) && typeof value === 'string' && /^\d+$/.test(value)) return formatAmount(BigInt(value))
  if (key === 'timestamp' && typeof value === 'number') return new Date(value * 1000).toLocaleString()
  if (key === 'priceImpactBps' && typeof value === 'number') return `${(value / 100).toFixed(2)}%`
  return typeof value === 'string' ? value : JSON.stringify(value)
}

function ReceiptCard({ opened, chainId, registry }: { opened: OpenedReceipt; chainId: number; registry?: string }) {
  const { receipt, cid, role, txHash } = opened
  const download = useMemo(() => URL.createObjectURL(new Blob([JSON.stringify(receipt, null, 2)], { type: 'application/json' })), [receipt])
  useEffect(() => () => URL.revokeObjectURL(download), [download])
  const registryLink = registry && explorer(chainId, `address/${registry}`)
  return (
    <section className="pool-card" aria-labelledby="history-receipt-heading">
      <h2 id="history-receipt-heading">Phiếu giao dịch</h2>
      <p className="history-memo"><span>Ghi chú đối soát</span><strong>{typeof receipt.memo === 'string' && receipt.memo ? receipt.memo : '(không có)'}</strong></p>
      <dl className="pool-values history-values">
        {Object.entries(receipt).filter(([key]) => key !== 'memo').map(([key, value]) => (
          <div key={key}><dt>{key}</dt><dd>{formatField(key, value)}</dd></div>
        ))}
        <div><dt>CID</dt><dd><a href={gatewayUrl(cid)} target="_blank" rel="noreferrer">{cid}</a></dd></div>
        <div><dt>Registry</dt><dd>{registryLink ? <a href={registryLink} target="_blank" rel="noreferrer">{registry}</a> : registry ?? '—'}</dd></div>
        <div><dt>Xem với vai trò</dt><dd>{role}</dd></div>
      </dl>
      <a className="pool-primary history-download" href={download} download={`receipt-${txHash.slice(0, 10)}.json`}>Tải JSON đã giải mã</a>
    </section>
  )
}
