import type { Address } from 'viem'
import type { Config } from 'wagmi'
import { getBlock, readContract } from 'wagmi/actions'
import type { DeployedContract } from '../lib/deployments.ts'
import { formatTokenAmount, parseTokenAmount } from '../lib/tokenAmounts.ts'

const BPS = 10_000n
const TOKEN_UNIT = 10n ** 18n
const SWAP_DEADLINE_SECONDS = 20n * 60n

export type SwapQuoteRequest = {
  chainId: number
  tokenIn: Address
  amountIn: bigint
  router: DeployedContract
  pair: DeployedContract
  reverse: boolean
}

export type SwapQuote = {
  amountOut: bigint
  reserveIn: bigint
  blockTimestamp: bigint
  fee: bigint
  feeBps: bigint
  rate: bigint
  impactBps: bigint
}

export async function readSwapQuote(config: Config, request: SwapQuoteRequest): Promise<SwapQuote> {
  const { chainId, tokenIn, amountIn, router, pair, reverse } = request
  const block = await getBlock(config, { chainId, blockTag: 'latest' })
  const blockNumber = block.number
  const [amountOut, reserves, poolFee] = await Promise.all([
    readContract(config, {
      ...router, chainId, blockNumber, functionName: 'getAmountOut', args: [tokenIn, amountIn],
    }),
    readContract(config, { ...pair, chainId, blockNumber, functionName: 'getReserves' }),
    readContract(config, { ...pair, chainId, blockNumber, functionName: 'feeBps' }),
  ])
  if (
    typeof amountOut !== 'bigint'
    || !Array.isArray(reserves)
    || typeof reserves[0] !== 'bigint'
    || typeof reserves[1] !== 'bigint'
    || (typeof poolFee !== 'number' && typeof poolFee !== 'bigint')
  ) {
    throw new Error('Unexpected swap quote response.')
  }
  const [reserveIn, reserveOut] = reverse ? [reserves[1], reserves[0]] : [reserves[0], reserves[1]]
  const feeBps = BigInt(poolFee)
  const expectedAtSpot = amountIn * (BPS - feeBps) * reserveOut
  const actualAtSpot = amountOut * reserveIn * BPS
  const impact = expectedAtSpot - actualAtSpot

  return {
    amountOut,
    reserveIn,
    blockTimestamp: block.timestamp,
    fee: amountIn * feeBps / BPS,
    feeBps,
    rate: amountOut * TOKEN_UNIT / amountIn,
    impactBps: impact > 0n && expectedAtSpot > 0n
      ? (impact * BPS + expectedAtSpot - 1n) / expectedAtSpot
      : 0n,
  }
}

export function parseSlippage(value: string): bigint | undefined {
  try {
    const bps = parseTokenAmount(value, 2)
    return bps < BPS ? bps : undefined
  } catch {
    return undefined
  }
}

export function minimumReceived(amountOut: bigint, slippageBps: bigint): bigint {
  return amountOut * (BPS - slippageBps) / BPS
}

export function prepareSwap(reviewedOutput: bigint, fresh: SwapQuote, slippageBps: bigint) {
  const difference = fresh.amountOut >= reviewedOutput
    ? fresh.amountOut - reviewedOutput
    : reviewedOutput - fresh.amountOut
  if (difference * BPS > reviewedOutput * slippageBps) return undefined

  const reviewedMinimum = minimumReceived(reviewedOutput, slippageBps)
  const freshMinimum = minimumReceived(fresh.amountOut, slippageBps)
  return {
    // A refreshed quote may tighten the floor, while the reviewed floor remains protected.
    amountOutMin: reviewedMinimum > freshMinimum ? reviewedMinimum : freshMinimum,
    deadline: fresh.blockTimestamp + SWAP_DEADLINE_SECONDS,
  }
}

export function displaySwapAmount(amount: bigint): string {
  const [whole, fraction = ''] = formatTokenAmount(amount).split('.')
  const shown = fraction.slice(0, 6).replace(/0+$/, '')
  if (amount > 0n && whole === '0' && !shown) return '<0.000001'
  return shown ? `${whole}.${shown}` : whole
}
