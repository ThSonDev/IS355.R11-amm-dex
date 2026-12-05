import type { Address } from 'viem'
import { formatTokenAmount } from '../lib/tokenAmounts.ts'
import { squareRoot } from './liquidity.ts'
import type { PoolAccounting } from './liquidity.ts'

const UNIT = 10n ** 18n
const YEAR = 365n * 24n * 60n * 60n

export function metrics(state: PoolAccounting) {
  const [a, b] = state.reserves
  const k = a * b
  return {
    k,
    lpValue: state.supply > 0n ? squareRoot(k) * UNIT / state.supply : undefined,
    tvl: a > 0n && b > 0n ? 2n * b : undefined,
    bPerA: a > 0n && b > 0n ? b * UNIT / a : undefined,
    aPerB: a > 0n && b > 0n ? a * UNIT / b : undefined,
    feesInB: a > 0n && b > 0n ? state.fees[0] * b / a + state.fees[1] : undefined,
  }
}

export function feeApr(fees: bigint | undefined, tvl: bigint | undefined, elapsed: bigint | undefined) {
  if (fees === undefined || !tvl || elapsed === undefined || elapsed <= 0n) return undefined
  return fees * YEAR * 10_000n / (tvl * elapsed)
}

export function walletFees(liquidity: bigint, supply: bigint, fees: bigint | undefined, baseline: bigint | undefined) {
  if (liquidity === 0n) return 0n
  if (supply <= 0n || fees === undefined || baseline === undefined) return undefined
  return (fees - baseline) * liquidity / supply
}

export function displayMetric(value: bigint, decimals: number, places = 8) {
  const [whole, fraction = ''] = formatTokenAmount(value, decimals).split('.')
  const shown = fraction.slice(0, places).replace(/0+$/, '')
  if (value !== 0n && (whole === '0' || whole === '-0') && !shown) {
    return value > 0n ? `<0.${'0'.repeat(places - 1)}1` : `>−0.${'0'.repeat(places - 1)}1`
  }
  return shown ? `${whole}.${shown}` : whole
}

function baselineKey(chainId: number, pair: Address, wallet: Address) {
  return `amm-dex:fee-baseline:${chainId}:${pair.toLowerCase()}:${wallet.toLowerCase()}`
}

export function readSavedFeeBaseline(chainId: number, pair: Address, wallet: Address) {
  try {
    const saved = localStorage.getItem(baselineKey(chainId, pair, wallet))
    return saved === null ? undefined : BigInt(saved)
  } catch {
    return undefined
  }
}

export function saveFeeBaseline(chainId: number, pair: Address, wallet: Address, fees: bigint) {
  localStorage.setItem(baselineKey(chainId, pair, wallet), fees.toString())
}
