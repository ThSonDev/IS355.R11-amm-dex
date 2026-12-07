// Pure helpers for the pool price chart; no imports so scripts/check-price-chart.mjs can run them in Node.
export type SyncLog = { blockNumber: bigint; args: { reserve0: bigint; reserve1: bigint } }
export type PricePoint = { block: bigint; price: number }
export type PriceStats = { last: number; min: number; max: number; count: number }

const SCALE = 10n ** 12n

/** One point per Sync: token1 per token0, adjusted for decimals. Syncs with an empty reserve (no price) are skipped. */
export function toPricePoints(logs: readonly SyncLog[], decimals0 = 18, decimals1 = 18): PricePoint[] {
  const points: PricePoint[] = []
  for (const { blockNumber, args: { reserve0, reserve1 } } of logs) {
    if (reserve0 === 0n || reserve1 === 0n) continue
    const scaled = reserve1 * 10n ** BigInt(decimals0) * SCALE / (reserve0 * 10n ** BigInt(decimals1))
    points.push({ block: blockNumber, price: Number(scaled) / Number(SCALE) })
  }
  return points
}

export function priceStats(points: readonly PricePoint[]): PriceStats | undefined {
  if (points.length === 0) return undefined
  const prices = points.map((point) => point.price)
  return { last: prices[prices.length - 1], min: Math.min(...prices), max: Math.max(...prices), count: points.length }
}

/** SVG polyline coordinates in a width x height box; a flat or single-block series is centred instead of divided by zero. */
export function chartPath(points: readonly PricePoint[], width: number, height: number, pad = 12): [number, number][] {
  const stats = priceStats(points)
  if (!stats) return []
  const first = points[0].block
  const blocks = Number(points[points.length - 1].block - first)
  const span = stats.max - stats.min
  return points.map((point) => [
    blocks === 0 ? width / 2 : pad + (Number(point.block - first) / blocks) * (width - 2 * pad),
    span === 0 ? height / 2 : height - pad - ((point.price - stats.min) / span) * (height - 2 * pad),
  ])
}
