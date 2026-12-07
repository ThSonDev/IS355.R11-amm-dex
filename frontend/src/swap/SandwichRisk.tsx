import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import type { Address } from 'viem'
import { apiFetch } from '../lib/auth.ts'
import { bpsToPercent, sandwichVerdict } from './sandwich.ts'
import type { SandwichCheck } from './sandwich.ts'
import { displaySwapAmount } from './swapQuote.ts'

/** One inline notice under the slippage control. Renders nothing on any error: the swap is never blocked by it. */
export function SandwichRisk({ tokenIn, amountIn, slippageBps, fromSymbol, toSymbol, onUseSafe }: {
  tokenIn?: Address
  amountIn?: bigint
  slippageBps?: bigint
  fromSymbol: string
  toSymbol: string
  onUseSafe: (percent: string) => void
}) {
  const valid = tokenIn !== undefined && amountIn !== undefined && amountIn > 0n && slippageBps !== undefined && slippageBps <= 5000n
  const params = valid ? `tokenIn=${tokenIn}&amountIn=${amountIn}&slippageBps=${slippageBps}` : undefined
  const [settled, setSettled] = useState<string>()
  useEffect(() => {
    const timer = window.setTimeout(() => setSettled(params), 400)
    return () => window.clearTimeout(timer)
  }, [params])

  const { data } = useQuery({
    queryKey: ['sandwich-check', settled],
    queryFn: () => apiFetch<SandwichCheck>(`/sandwich/check?${settled}`),
    enabled: settled !== undefined && settled === params,
    retry: false,
  })
  if (!data || settled !== params) return null

  const verdict = sandwichVerdict(data)
  if (!verdict.risky) return <p className="swap-notice" data-tone="ok">No profitable sandwich at this slippage.</p>
  return (
    <div className="swap-notice swap-sandwich" data-tone="warning">
      <p>
        Sandwich risk: an attacker could take ~{displaySwapAmount(BigInt(data.attack.grossProfit))} {fromSymbol} (gross, before gas),
        and you would lose ~{displaySwapAmount(BigInt(data.attack.victimLoss))} {toSymbol}.
        Safe slippage ≤ {bpsToPercent(verdict.safeBps)}% (attacker cost 0.05 {fromSymbol}).
      </p>
      <button type="button" className="swap-small" onClick={() => onUseSafe(bpsToPercent(verdict.safeBps))}>Use safe slippage</button>
      <small>Model: Zhou et al., IEEE S&amp;P 2021</small>
    </div>
  )
}
