import { formatUnits, parseAbi } from 'viem'
import type { Address, Hash } from 'viem'
import { getLogs } from 'viem/actions'
import type { Config } from 'wagmi'
import { getBlock, readContracts, signMessage } from 'wagmi/actions'
import { apiFetch, signAuth } from '../lib/auth.ts'
import type { Deployment } from '../lib/deployments.ts'
import { getContract } from '../lib/deployments.ts'
import { LOG_CHUNK_BLOCKS } from '../lib/logChunk.ts'
import { gatewayUrl } from '../governance/governance.ts'
import { isLargeSwap } from '../swap/receiptMemo.ts'
import { decryptReceipt } from './receiptCrypto.ts'
import type { Envelope } from './receiptCrypto.ts'

const swapExecuted = parseAbi([
  'event SwapExecuted(address indexed trader, address indexed tokenIn, address tokenOut, uint256 amountIn, uint256 amountOut, uint256 feeAmount, uint256 reserveInBefore, uint256 reserveOutBefore, address to)',
])[0]
const LOG_RANGE = LOG_CHUNK_BLOCKS - 1n

export type SwapRow = {
  txHash: Hash
  timestamp: number
  direction: string
  amountIn: bigint
  amountOut: bigint
  /** Output per 1 input, 18-decimal fixed point. */
  price: bigint
  large: boolean
  cid: string
}

/** Swaps of one trader since deployment (newest first) with their on-chain receipt CID ("" = none yet). */
export async function readSwaps(config: Config, deployment: Deployment, wallet: Address): Promise<SwapRow[]> {
  const chainId = deployment.chainId
  const router = getContract(deployment, 'AMMRouter')
  const registry = getContract(deployment, 'DEXRegistry')
  const tokenA = getContract(deployment, 'TokenA')
  if (!router || !registry || !tokenA) throw new Error('Deployment is missing Router, Registry or TokenA')

  const client = config.getClient({ chainId })
  const latest = await getBlock(config, { chainId, blockTag: 'latest' })
  const logs = []
  for (let from = BigInt(deployment.deployBlock); from <= latest.number; from += LOG_RANGE + 1n) {
    const to = from + LOG_RANGE < latest.number ? from + LOG_RANGE : latest.number
    logs.push(...await getLogs(client, {
      address: router.address, event: swapExecuted, args: { trader: wallet }, fromBlock: from, toBlock: to, strict: true,
    }))
  }
  if (logs.length === 0) return []

  const blocks = new Map<bigint, number>()
  for (const blockNumber of new Set(logs.map((log) => log.blockNumber))) {
    blocks.set(blockNumber, Number((await getBlock(config, { chainId, blockNumber })).timestamp))
  }
  const receipts = await readContracts(config, {
    allowFailure: false,
    contracts: logs.map((log) => ({
      address: registry.address, abi: registry.abi, chainId, functionName: 'getReceipt', args: [log.transactionHash],
    })),
  }) as readonly { cid: string }[]

  return logs.map((log, i) => {
    const { tokenIn, amountIn, amountOut, reserveInBefore } = log.args
    return {
      txHash: log.transactionHash,
      timestamp: blocks.get(log.blockNumber) ?? 0,
      direction: tokenIn.toLowerCase() === tokenA.address.toLowerCase() ? 'TKA → TKB' : 'TKB → TKA',
      amountIn,
      amountOut,
      price: amountIn === 0n ? 0n : (amountOut * 10n ** 18n) / amountIn,
      large: isLargeSwap(amountIn, reserveInBefore),
      cid: receipts[i].cid,
    }
  }).reverse()
}

export const formatAmount = (value: bigint) => Number(formatUnits(value, 18)).toLocaleString(undefined, { maximumFractionDigits: 6 })

export type OpenedReceipt = { txHash: Hash; cid: string; role: string; receipt: Record<string, unknown> }

/** Sign in with the wallet, get the key, download the envelope from the gateway and decrypt it. */
export async function openReceipt(config: Config, chainId: number, txHash: Hash): Promise<OpenedReceipt> {
  const hash = txHash.toLowerCase() as Hash
  const auth = await signAuth((message) => signMessage(config, { message }), 'receipt-key', chainId, hash)
  const { key, cid, role } = await apiFetch<{ key: string; cid: string; role: string }>('/receipts/key', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ txHash: hash, ...auth }),
  })
  let envelope: Envelope
  try {
    const response = await fetch(gatewayUrl(cid))
    if (!response.ok) throw new Error(String(response.status))
    envelope = await response.json() as Envelope
  } catch {
    throw new Error(`Không tải được biên lai từ IPFS gateway (CID ${cid}).`)
  }
  try {
    return { txHash: hash, cid, role, receipt: await decryptReceipt(envelope, key) }
  } catch {
    throw new Error('Không giải mã được biên lai (sai khóa hoặc dữ liệu bị sửa).')
  }
}

export const receiptErrors = (auditorMode: boolean): Record<number, string> => ({
  400: 'txHash hoặc chữ ký không đúng định dạng.',
  403: auditorMode ? 'Ví này không có quyền AUDITOR.' : 'Ví này không phải trader của giao dịch và không có quyền AUDITOR.',
  404: 'Giao dịch này chưa có biên lai.',
})
