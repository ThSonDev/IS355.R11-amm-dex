import { parseAbi, zeroAddress } from 'viem'
import type { Address, Hash } from 'viem'
import { getLogs } from 'viem/actions'
import type { Config } from 'wagmi'
import type { DeployedContract } from '../lib/deployments.ts'
import { LOG_CHUNK_BLOCKS } from '../lib/logChunk.ts'
import { readPoolAccounting } from './liquidity.ts'
import type { Amounts, PoolAccounting, PoolSnapshot } from './liquidity.ts'
import { metrics } from './poolMetrics.ts'

const [swapEvent, syncEvent, feeEvent, transferEvent, mintEvent] = parseAbi([
  'event Swap(address indexed sender, uint256 amount0In, uint256 amount1In, uint256 amount0Out, uint256 amount1Out, address indexed to)',
  'event Sync(uint256 reserve0, uint256 reserve1)',
  'event FeeUpdated(uint16 oldFeeBps, uint16 newFeeBps)',
  'event Transfer(address indexed from, address indexed to, uint256 value)',
  'event Mint(address indexed sender, uint256 amount0, uint256 amount1, address indexed to)',
])

type SwapComparison = {
  hash: Hash
  block: bigint
  before: PoolAccounting
  after: PoolAccounting
  charged: Amounts
}

export type PoolHistory = { checkedBlock: bigint; checkedHash: Hash; latest?: SwapComparison }

async function findLatest<Log extends { blockNumber: bigint | null; logIndex: number | null }>(
  from: bigint, to: bigint, read: (start: bigint, end: bigint) => Promise<Log[]>,
) {
  for (let end = to; end >= from;) {
    const start = end - from < LOG_CHUNK_BLOCKS - 1n ? from : end - (LOG_CHUNK_BLOCKS - 1n)
    const logs = await read(start, end)
    if (logs.length) {
      return logs.reduce((latest, log) => {
        if (log.blockNumber === null || log.logIndex === null) return latest
        if (latest.blockNumber === null || latest.logIndex === null) return log
        return log.blockNumber > latest.blockNumber
          || (log.blockNumber === latest.blockNumber && log.logIndex > latest.logIndex) ? log : latest
      })
    }
    end = start - 1n
  }
  return undefined
}

export async function readPoolHistory(
  config: Config, chainId: number, pair: DeployedContract, deployedAt: bigint,
  snapshot: PoolSnapshot, previous: PoolHistory | undefined,
): Promise<PoolHistory> {
  const { blockNumber, blockHash, parentHash } = snapshot
  if (previous?.checkedHash === blockHash) return previous
  const incremental = previous && previous.checkedBlock + 1n === blockNumber && previous.checkedHash === parentHash
  const fromBlock = incremental ? previous.checkedBlock + 1n : deployedAt
  const client = config.getClient({ chainId })
  const latest = await findLatest(fromBlock, blockNumber, (from, to) => getLogs(client, {
    address: pair.address, event: swapEvent, fromBlock: from, toBlock: to, strict: true,
  }))
  const result = { checkedBlock: blockNumber, checkedHash: blockHash }
  if (!latest || latest.blockNumber === null || latest.transactionHash === null || latest.logIndex === null) {
    return { ...result, latest: incremental ? previous.latest : undefined }
  }
  if (latest.blockNumber === 0n) throw new Error('Prior pool state is unavailable.')

  const [prior, events] = await Promise.all([
    readPoolAccounting(config, chainId, pair, latest.blockNumber - 1n),
    getLogs(client, {
      address: pair.address, events: [swapEvent, syncEvent, feeEvent, transferEvent],
      fromBlock: latest.blockNumber, toBlock: latest.blockNumber, strict: true,
    }),
  ])
  let reserves = prior.reserves
  let beforeSync = reserves
  let supply = prior.supply
  let fees = prior.fees
  let feeBps = prior.feeBps
  // Replay this block in log order so earlier swaps, mints and fee changes are included.
  for (const event of events.sort((a, b) => (a.logIndex ?? 0) - (b.logIndex ?? 0))) {
    switch (event.eventName) {
      case 'Sync':
        beforeSync = reserves
        reserves = [event.args.reserve0, event.args.reserve1]
        break
      case 'FeeUpdated':
        feeBps = BigInt(event.args.newFeeBps)
        break
      case 'Transfer':
        if (event.args.from === zeroAddress) supply += event.args.value
        if (event.args.to === zeroAddress) supply -= event.args.value
        break
      case 'Swap': {
        const charged: Amounts = [
          event.args.amount0In * feeBps / 10_000n,
          event.args.amount1In * feeBps / 10_000n,
        ]
        const afterFees: Amounts = [fees[0] + charged[0], fees[1] + charged[1]]
        if (event.logIndex === latest.logIndex) {
          return {
            ...result,
            latest: {
              hash: latest.transactionHash,
              block: latest.blockNumber,
              before: { reserves: beforeSync, supply, fees, feeBps },
              after: { reserves, supply, fees: afterFees, feeBps },
              charged,
            },
          }
        }
        fees = afterFees
        break
      }
    }
  }
  throw new Error('Matching swap log is unavailable.')
}

export async function readWalletFeeBaseline(
  config: Config, chainId: number, pair: DeployedContract, wallet: Address, deployedAt: bigint, head: bigint,
) {
  const client = config.getClient({ chainId })
  const mint = await findLatest(deployedAt, head, (fromBlock, toBlock) => getLogs(client, {
    address: pair.address, event: mintEvent, args: { to: wallet }, fromBlock, toBlock, strict: true,
  }))
  if (!mint || mint.blockNumber === null) return undefined
  const deposit = await readPoolAccounting(config, chainId, pair, mint.blockNumber)
  return metrics(deposit).feesInB
}
