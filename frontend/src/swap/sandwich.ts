// Pure helpers for the sandwich-risk notice (GET /sandwich/check, ARCHITECTURE 6.1); no imports so Node can run them.
export type SandwichCheck = {
  attack: { grossProfit: string; victimLoss: string }
  costs: { cost: string; attackProfitable: boolean; safeToleranceBps: number }[]
}

// The lowest attacker cost modelled (0.05 token) gives the most protective tolerance.
const HEADLINE_COST = '0.05'

export type SandwichVerdict = { risky: false } | { risky: true; safeBps: number }

/** Risky when any modelled attacker cost still leaves a profit. safeBps is a whole number >= 1 (the API gives a float). */
export function sandwichVerdict(check: SandwichCheck): SandwichVerdict {
  if (!check.costs.some((row) => row.attackProfitable)) return { risky: false }
  const row = check.costs.find((entry) => entry.cost === HEADLINE_COST) ?? check.costs[0]
  return { risky: true, safeBps: Math.max(1, Math.floor(row.safeToleranceBps)) }
}

/** Slippage field text for a tolerance in basis points: 37 -> "0.37", 50 -> "0.5". */
export function bpsToPercent(bps: number): string {
  return String(bps / 100)
}
