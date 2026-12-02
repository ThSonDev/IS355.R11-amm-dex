import { erc20Abi } from 'viem'
import type { Config } from 'wagmi'
import { getBlock, readContract } from 'wagmi/actions'
import type { DeployedContract } from '../lib/deployments.ts'
import { formatTokenAmount } from '../lib/tokenAmounts.ts'

export type Amounts = readonly [bigint, bigint]
export type PoolContracts = {
  tokenA: DeployedContract
  tokenB: DeployedContract
  pair: DeployedContract
  router: DeployedContract
}
export type PoolSnapshot = {
  reserves: Amounts
  holdings: Amounts
  supply: bigint
  minimumLiquidity: bigint
  heldLp: bigint
}

const BPS = 10_000n

export async function readPoolSnapshot(config: Config, chainId: number, pool: PoolContracts): Promise<PoolSnapshot> {
  const block = await getBlock(config, { chainId, blockTag: 'latest' })
  const at = { chainId, blockNumber: block.number }
  const [reserves, supply, minimumLiquidity, heldLp, balanceA, balanceB] = await Promise.all([
    readContract(config, { ...pool.pair, ...at, functionName: 'getReserves' }),
    readContract(config, { ...at, address: pool.pair.address, abi: erc20Abi, functionName: 'totalSupply' }),
    readContract(config, { ...pool.pair, ...at, functionName: 'MINIMUM_LIQUIDITY' }),
    ...[pool.pair, pool.tokenA, pool.tokenB].map(({ address }) => readContract(config, {
      ...at, address, abi: erc20Abi, functionName: 'balanceOf', args: [pool.pair.address],
    })),
  ])
  if (!Array.isArray(reserves) || typeof reserves[0] !== 'bigint' || typeof reserves[1] !== 'bigint'
    || typeof minimumLiquidity !== 'bigint' || heldLp === undefined || balanceA === undefined || balanceB === undefined) {
    throw new Error('Unexpected response from the pool.')
  }
  return { reserves: [reserves[0], reserves[1]], holdings: [balanceA, balanceB], supply, minimumLiquidity, heldLp }
}

export async function quoteCounterpart(config: Config, chainId: number, router: DeployedContract, amount: bigint, reserves: Amounts) {
  const result = await readContract(config, {
    ...router, chainId, functionName: 'quote', args: [amount, ...reserves],
  })
  if (typeof result !== 'bigint') throw new Error('Unexpected quote from the router.')
  return result
}

function squareRoot(value: bigint) {
  if (value < 2n) return value
  let root = value
  let next = (root + 1n) / 2n
  while (next < root) {
    root = next
    next = (root + value / root) / 2n
  }
  return root
}

export function previewDeposit(pool: PoolSnapshot, desired: Amounts, walletLp: bigint) {
  const [reserveA, reserveB] = pool.reserves
  const [desiredA, desiredB] = desired
  if (desiredA <= 0n || desiredB <= 0n) return undefined

  let amountA = desiredA
  let amountB = desiredB
  if (reserveA !== 0n || reserveB !== 0n) {
    if (reserveA === 0n || reserveB === 0n) return undefined
    const optimalB = desiredA * reserveB / reserveA
    if (optimalB <= desiredB) amountB = optimalB
    else amountA = desiredB * reserveA / reserveB
  }
  if (amountA <= 0n || amountB <= 0n) return undefined

  const mintedA = amountA + pool.holdings[0] - reserveA
  const mintedB = amountB + pool.holdings[1] - reserveB
  if (mintedA <= 0n || mintedB <= 0n) return undefined

  let liquidity: bigint
  let locked = 0n
  if (pool.supply === 0n) {
    locked = pool.minimumLiquidity
    liquidity = squareRoot(mintedA * mintedB) - locked
  } else {
    if (reserveA === 0n || reserveB === 0n) return undefined
    const lpA = mintedA * pool.supply / reserveA
    const lpB = mintedB * pool.supply / reserveB
    liquidity = lpA < lpB ? lpA : lpB
  }
  if (liquidity <= 0n) return undefined
  return {
    amounts: [amountA, amountB] as Amounts,
    liquidity,
    share: (walletLp + liquidity) * BPS / (pool.supply + liquidity + locked),
  }
}

export function underlyingAmounts(pool: PoolSnapshot, liquidity: bigint): Amounts {
  if (pool.supply === 0n) return [0n, 0n]
  return [liquidity * pool.holdings[0] / pool.supply, liquidity * pool.holdings[1] / pool.supply]
}

export function shareOfPool(liquidity: bigint, pool: PoolSnapshot) {
  return pool.supply === 0n ? 0n : liquidity * BPS / pool.supply
}

export function minimumAfterSlippage(amount: bigint, slippageBps: bigint) {
  const minimum = amount * (BPS - slippageBps) / BPS
  return minimum === 0n && amount > 0n ? 1n : minimum
}

export function displayLiquidityAmount(amount: bigint) {
  const [whole, fraction = ''] = formatTokenAmount(amount).split('.')
  const shown = fraction.slice(0, 6).replace(/0+$/, '')
  if (amount > 0n && whole === '0' && !shown) return '<0.000001'
  return shown ? `${whole}.${shown}` : whole
}
