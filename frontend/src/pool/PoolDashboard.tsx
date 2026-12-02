import { skipToken, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import type { Address } from 'viem'
import { useConfig } from 'wagmi'
import { getBlock } from 'wagmi/actions'
import { anvil } from 'wagmi/chains'
import type { DeployedContract } from '../lib/deployments.ts'
import { formatTokenAmount } from '../lib/tokenAmounts.ts'
import type { PoolSnapshot } from './liquidity.ts'
import { readPoolHistory, readWalletFeeBaseline } from './poolHistory.ts'
import type { PoolHistory } from './poolHistory.ts'
import { displayMetric, feeApr, metrics, readSavedFeeBaseline, walletFees } from './poolMetrics.ts'
import './PoolDashboard.css'

function Metric({ value, unit = '', decimals = 18, places = 8 }: {
  value?: bigint
  unit?: string
  decimals?: number
  places?: number
}) {
  return value === undefined ? '—' : (
    <span title={formatTokenAmount(value, decimals)}>{displayMetric(value, decimals, places)}{unit}</span>
  )
}

export function PoolDashboard({ chainId, pair, deployBlock, wallet, liquidity, snapshot }: {
  chainId: number
  pair: DeployedContract
  deployBlock: number
  wallet: Address
  liquidity: bigint | undefined
  snapshot: PoolSnapshot
}) {
  const config = useConfig()
  const queryClient = useQueryClient()
  const historyKey = ['pool-swap-comparison', chainId, pair.address, deployBlock]
  const history = useQuery({
    queryKey: historyKey,
    queryFn: () => readPoolHistory(
      config, chainId, pair, BigInt(deployBlock), snapshot, queryClient.getQueryData<PoolHistory>(historyKey),
    ),
    retry: false,
  })
  const { refetch: refreshHistory } = history
  useEffect(() => {
    void refreshHistory({ cancelRefetch: false })
  }, [snapshot.blockHash, refreshHistory])

  const deploymentTime = useQuery({
    queryKey: ['pool-deployment-time', chainId, pair.address, deployBlock],
    queryFn: async () => (await getBlock(config, { chainId, blockNumber: BigInt(deployBlock) })).timestamp,
    staleTime: Infinity,
    retry: false,
  })
  const deposits = useQuery({
    queryKey: ['pool-fee-baseline', chainId, pair.address, wallet, liquidity?.toString(), deployBlock],
    queryFn: chainId === anvil.id && liquidity !== undefined && liquidity > 0n
      ? async () => {
        const block = await getBlock(config, { chainId, blockTag: 'latest' })
        return await readWalletFeeBaseline(config, chainId, pair, wallet, BigInt(deployBlock), block.number) ?? null
      }
      : skipToken,
    retry: false,
  })
  const live = metrics(snapshot)
  const elapsed = deploymentTime.data === undefined ? undefined : snapshot.timestamp - deploymentTime.data
  const apr = feeApr(live.feesInB, live.tvl, elapsed)
  const baseline = chainId === anvil.id ? deposits.data ?? undefined : readSavedFeeBaseline(chainId, pair.address, wallet)
  const estimate = liquidity === undefined ? undefined : walletFees(liquidity, snapshot.supply, live.feesInB, baseline)
  const latest = history.data?.latest

  return (
    <section className="pool-dashboard" aria-labelledby="pool-dashboard-heading">
      <h2 id="pool-dashboard-heading">Pool dashboard</h2>
      <div className="pool-dashboard-layout">
        <section className="pool-card" aria-labelledby="market-heading">
          <h3 id="market-heading">Market and fees</h3>
          <dl className="pool-values">
            <div><dt>Reserves</dt><dd><Metric value={snapshot.reserves[0]} unit=" TKA" /> / <Metric value={snapshot.reserves[1]} unit=" TKB" /></dd></div>
            <div><dt>1 TKA</dt><dd><Metric value={live.bPerA} unit=" TKB" /></dd></div>
            <div><dt>1 TKB</dt><dd><Metric value={live.aPerB} unit=" TKA" /></dd></div>
            <div><dt>TVL</dt><dd><Metric value={live.tvl} unit=" TKB" /></dd></div>
            <div><dt>k (TKA × TKB)</dt><dd><Metric value={live.k} decimals={36} /></dd></div>
            <div><dt>√k per LP</dt><dd><Metric value={live.lpValue} decimals={18} places={12} /></dd></div>
            <div><dt>Swap fee</dt><dd><Metric value={snapshot.feeBps} decimals={2} unit="%" /></dd></div>
            <div><dt>Cumulative fees</dt><dd><Metric value={live.feesInB} unit=" TKB" /></dd></div>
            <div><dt>Fee APR (estimated)</dt><dd><Metric value={apr} decimals={2} unit="%" /></dd></div>
            <div><dt>Your fees (estimated)</dt><dd><Metric value={estimate} unit=" TKB" /></dd></div>
          </dl>
          <p className="dashboard-note">
            Fee APR uses the pool’s lifetime. Your fee estimate uses your current LP share since your last recorded deposit.
          </p>
          {apr === undefined && deploymentTime.isError && <p className="dashboard-note">Deployment time is unavailable from this RPC.</p>}
          {estimate === undefined && liquidity !== undefined && liquidity > 0n && (
            <p className="dashboard-note">{deposits.isFetching ? 'Finding your deposit baseline…' : 'Deposit fee baseline unavailable.'}</p>
          )}
        </section>
        <section className="pool-card" aria-labelledby="latest-swap-heading">
          <h3 id="latest-swap-heading">Before and after the latest swap</h3>
          {history.isError ? (
            <>
              <p className="dashboard-note">Historical swap state is unavailable from this RPC.</p>
              <div className="pool-options"><button type="button" onClick={() => { void refreshHistory() }}>Retry</button></div>
            </>
          ) : latest ? (
            <>
              <p className="dashboard-note" title={latest.hash}>Block {latest.block.toString()} · {latest.hash.slice(0, 10)}…{latest.hash.slice(-6)}</p>
              <SwapComparisonTable comparison={latest} />
              <dl className="pool-values">
                <div><dt>Fee charged in this swap</dt><dd><Metric value={latest.charged[0]} unit=" TKA" /> / <Metric value={latest.charged[1]} unit=" TKB" /></dd></div>
              </dl>
            </>
          ) : <p className="dashboard-note">{history.isPending ? 'Reading swap history…' : 'No swaps recorded for this pool yet.'}</p>}
        </section>
      </div>
    </section>
  )
}

function SwapComparisonTable({ comparison }: { comparison: NonNullable<PoolHistory['latest']> }) {
  const before = metrics(comparison.before)
  const after = metrics(comparison.after)
  const rows = [
    { label: 'k (TKA × TKB)', before: before.k, after: after.k, decimals: 36 },
    { label: '√k per LP', before: before.lpValue, after: after.lpValue, decimals: 18 },
    { label: 'Cumulative TKA fees', before: comparison.before.fees[0], after: comparison.after.fees[0], decimals: 18 },
    { label: 'Cumulative TKB fees', before: comparison.before.fees[1], after: comparison.after.fees[1], decimals: 18 },
  ]
  return (
    <table className="dashboard-comparison" aria-label="Latest swap comparison">
      <thead><tr><th scope="col">Metric</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.label}>
            <th scope="row">{row.label}</th>
            <td><Metric value={row.before} decimals={row.decimals} places={12} /></td>
            <td><Metric value={row.after} decimals={row.decimals} places={12} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
