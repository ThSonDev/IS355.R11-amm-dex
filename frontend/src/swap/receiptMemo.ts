import type { Hash, Hex } from 'viem'

export const MEMO_LENGTH = 200
const configuredBps = import.meta.env.VITE_LARGE_TRADE_BPS ?? '200'
const threshold = /^\d{1,5}$/.test(configuredBps) && Number(configuredBps) <= 10_000
  ? BigInt(configuredBps)
  : 200n

export function isLargeSwap(amountIn: bigint, reserveIn: bigint) {
  return reserveIn > 0n && amountIn * 10_000n >= threshold * reserveIn
}

export function buildMemoMessage(hash: Hash, memo: string) {
  return `IS355 AMM DEX Receipt Memo\ntxHash: ${hash.toLowerCase()}\nmemo: ${memo}`
}

export async function postReceiptMemo(hash: Hash, memo: string, signature: Hex, signal: AbortSignal) {
  const endpoint = '/api/receipts/memo'
  const timeout = AbortSignal.any([signal, AbortSignal.timeout(4500)])
  const body = JSON.stringify({ txHash: hash, memo, signature })
  for (const delay of [0, 250, 750]) {
    if (delay) await new Promise<void>((resolve) => window.setTimeout(resolve, delay))
    const response = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
      signal: timeout,
    })
    if (response.ok) {
      const result: unknown = await response.json()
      if (typeof result === 'object' && result !== null && 'status' in result && result.status === 'ok'
        && 'txHash' in result && result.txHash === hash.toLowerCase()) return
      throw new Error('Unexpected response from the receipt service.')
    }
    // The backend RPC may briefly lag the wallet RPC after broadcast.
    if (response.status !== 404) throw new Error('The receipt service rejected the memo.')
  }
  throw new Error('The receipt service could not find the swap.')
}
