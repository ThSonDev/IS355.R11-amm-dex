import { parseAbi } from 'viem'
import type { Address } from 'viem'
import type { Config } from 'wagmi'
import { getBlock, readContracts } from 'wagmi/actions'

const abi = parseAbi([
  'function balanceOf(address account) view returns (uint256)',
  'function totalSupply() view returns (uint256)',
  'function earned(address account) view returns (uint256)',
  'function rewardRate() view returns (uint256)',
  'function periodFinish() view returns (uint256)',
])
const DAY = 86_400n

export type FarmSnapshot = Awaited<ReturnType<typeof readFarm>>

export async function readFarm(config: Config, chainId: number, address: Address, wallet: Address) {
  const block = await getBlock(config, { chainId, blockTag: 'latest' })
  const sampledAt = performance.now()
  const contract = { address, abi, chainId }
  const [staked, total, earned, rate, finish] = await readContracts(config, {
    allowFailure: false,
    blockNumber: block.number,
    contracts: [
      { ...contract, functionName: 'balanceOf', args: [wallet] },
      { ...contract, functionName: 'totalSupply' },
      { ...contract, functionName: 'earned', args: [wallet] },
      { ...contract, functionName: 'rewardRate' },
      { ...contract, functionName: 'periodFinish' },
    ],
  })
  return { staked, total, earned, rate, finish, timestamp: block.timestamp, sampledAt }
}

export function farmProjection(snapshot: FarmSnapshot, elapsed: bigint) {
  const available = snapshot.finish > snapshot.timestamp ? snapshot.finish - snapshot.timestamp : 0n
  const accruedFor = elapsed < available ? elapsed : available
  const remaining = available - accruedFor
  const rewardsFor = (seconds: bigint) => snapshot.total > 0n
    ? snapshot.rate * seconds * snapshot.staked / snapshot.total
    : 0n
  return {
    earned: snapshot.earned + rewardsFor(accruedFor),
    daily: remaining > 0n ? rewardsFor(DAY) : 0n,
    remaining,
  }
}

export function formatFarmTime(seconds: bigint) {
  const days = seconds / DAY
  const hours = seconds % DAY / 3600n
  const minutes = seconds % 3600n / 60n
  if (days > 0n) return `${days}d ${hours}h ${minutes}m`
  if (hours > 0n) return `${hours}h ${minutes}m`
  return `${minutes}m ${seconds % 60n}s`
}
