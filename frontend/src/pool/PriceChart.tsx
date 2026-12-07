import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useConfig } from 'wagmi'
import type { DeployedContract } from '../lib/deployments.ts'
import type { PoolSnapshot } from './liquidity.ts'
import { chartPath, priceStats } from './priceChart.ts'
import { readPriceHistory } from './priceHistory.ts'
import type { PriceHistory } from './priceHistory.ts'
import './PriceChart.css'

const WIDTH = 640
const HEIGHT = 220
const fmt = (value: number) => value.toLocaleString(undefined, { maximumFractionDigits: 6 })

export function PriceChart({ chainId, pair, deployBlock, snapshot }: {
  chainId: number
  pair: DeployedContract
  deployBlock: number
  snapshot: PoolSnapshot
}) {
  const config = useConfig()
  const queryClient = useQueryClient()
  const key = ['pool-price-history', chainId, pair.address, deployBlock]
  const history = useQuery({
    queryKey: key,
    queryFn: () => readPriceHistory(config, chainId, pair, BigInt(deployBlock), snapshot, queryClient.getQueryData<PriceHistory>(key)),
    retry: false,
  })
  // The pool page already re-reads its snapshot on every block; a new head means maybe a new Sync.
  const { refetch } = history
  useEffect(() => { void refetch({ cancelRefetch: false }) }, [snapshot.blockHash, refetch])

  const points = history.data?.points ?? []
  const stats = priceStats(points)
  const path = chartPath(points, WIDTH, HEIGHT)
  const label = 'TKB per TKA'

  return (
    <section className="pool-card price-chart" aria-labelledby="price-chart-heading">
      <h2 id="price-chart-heading">Price history ({label})</h2>
      {history.isError ? (
        <p role="alert" className="pool-error">
          Could not read price history. <button type="button" className="governance-link" onClick={() => { void refetch() }}>Retry</button>
        </p>
      ) : !history.data ? (
        <p role="status">Reading price history…</p>
      ) : !stats ? (
        <p className="pool-note">No price yet: the pool has no Sync event (add liquidity or swap).</p>
      ) : (
        <>
          <dl className="pool-values price-chart-stats">
            <div><dt>Last</dt><dd>{fmt(stats.last)}</dd></div>
            <div><dt>Min</dt><dd>{fmt(stats.min)}</dd></div>
            <div><dt>Max</dt><dd>{fmt(stats.max)}</dd></div>
            <div><dt>Points</dt><dd>{stats.count}</dd></div>
          </dl>
          <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" className="price-chart-svg"
            aria-label={`Line chart of ${label}: ${stats.count} points, last ${fmt(stats.last)}, min ${fmt(stats.min)}, max ${fmt(stats.max)}`}>
            <title>{`${label} by block, ${stats.count} points`}</title>
            <line x1="0" x2={WIDTH} y1="12" y2="12" className="price-chart-grid" />
            <line x1="0" x2={WIDTH} y1={HEIGHT - 12} y2={HEIGHT - 12} className="price-chart-grid" />
            {path.length > 1 && <polyline points={path.map(([x, y]) => `${x},${y}`).join(' ')} className="price-chart-line" />}
            {path.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={path.length > 40 ? 0 : 3.5} className="price-chart-dot" />)}
          </svg>
          <p className="pool-note">
            Blocks {points[0].block.toString()} to {points[points.length - 1].block.toString()}, one point per pool Sync.
          </p>
        </>
      )}
    </section>
  )
}
