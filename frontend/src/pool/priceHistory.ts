import { parseAbi } from 'viem'
import type { Hash } from 'viem'
import { getLogs } from 'viem/actions'
import type { Config } from 'wagmi'
import type { DeployedContract } from '../lib/deployments.ts'
import { LOG_CHUNK_BLOCKS } from '../lib/logChunk.ts'
import { toPricePoints } from './priceChart.ts'
import type { PricePoint } from './priceChart.ts'

const [syncEvent] = parseAbi(['event Sync(uint256 reserve0, uint256 reserve1)'])

export type PriceHistory = { checkedBlock: bigint; checkedHash: Hash; points: PricePoint[] }

/** Pair Sync logs from deployBlock to `head`, chunked; reuses `previous` when the chain only grew by whole blocks. */
export async function readPriceHistory(
  config: Config, chainId: number, pair: DeployedContract, deployBlock: bigint,
  head: { blockNumber: bigint; blockHash: Hash; parentHash: Hash }, previous: PriceHistory | undefined,
): Promise<PriceHistory> {
  if (previous?.checkedHash === head.blockHash) return previous
  const incremental = previous && previous.checkedBlock + 1n === head.blockNumber && previous.checkedHash === head.parentHash
  const client = config.getClient({ chainId })
  const logs = []
  for (let from = incremental ? head.blockNumber : deployBlock; from <= head.blockNumber; from += LOG_CHUNK_BLOCKS) {
    const to = from + LOG_CHUNK_BLOCKS - 1n < head.blockNumber ? from + LOG_CHUNK_BLOCKS - 1n : head.blockNumber
    logs.push(...await getLogs(client, { address: pair.address, event: syncEvent, fromBlock: from, toBlock: to, strict: true }))
  }
  // The pool page treats reserve0 as TokenA and reserve1 as TokenB, both 18 decimals.
  const points = toPricePoints(logs.map((log) => ({ blockNumber: log.blockNumber, args: log.args })))
  return { checkedBlock: head.blockNumber, checkedHash: head.blockHash, points: incremental ? [...previous.points, ...points] : points }
}
