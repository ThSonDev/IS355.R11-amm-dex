// Self-check, no test runner: node scripts/check-price-chart.mjs (Node >= 24 strips the types)
import assert from 'node:assert/strict'
import { chartPath, priceStats, toPricePoints } from '../src/pool/priceChart.ts'

const e18 = (n) => BigInt(n) * 10n ** 18n
const log = (blockNumber, reserve0, reserve1) => ({ blockNumber: BigInt(blockNumber), args: { reserve0, reserve1 } })

// empty
assert.deepEqual(toPricePoints([]), [])
assert.equal(priceStats([]), undefined)
assert.deepEqual(chartPath([], 100, 50), [])

// one point: 10000 TKA / 12000 TKB -> 1.2, flat series is centred
const one = toPricePoints([log(5, e18(10000), e18(12000))])
assert.deepEqual(one, [{ block: 5n, price: 1.2 }])
assert.deepEqual(priceStats(one), { last: 1.2, min: 1.2, max: 1.2, count: 1 })
assert.deepEqual(chartPath(one, 100, 50), [[50, 25]])

// several points, ordered; empty-reserve Sync skipped
const many = toPricePoints([log(1, e18(100), e18(100)), log(2, 0n, 0n), log(3, e18(200), e18(100)), log(4, e18(50), e18(100))])
assert.deepEqual(many.map((p) => p.price), [1, 0.5, 2])
assert.deepEqual(priceStats(many), { last: 2, min: 0.5, max: 2, count: 3 })
const path = chartPath(many, 100, 50, 0)
assert.deepEqual(path[0], [0, 50 - ((1 - 0.5) / 1.5) * 50]) // first block -> x 0
assert.deepEqual(path[2], [100, 0]) // last block, max price -> top right

// decimals: 1 token0 (6 decimals) = 2 token1 (18 decimals) -> price 2
assert.equal(toPricePoints([log(1, 1_000_000n, e18(2))], 6, 18)[0].price, 2)
// and the other way: token0 18 decimals, token1 6 decimals
assert.equal(toPricePoints([log(1, e18(1), 2_000_000n)], 18, 6)[0].price, 2)
console.log('[PASS] price chart helpers')
