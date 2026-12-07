# How a volatility-aware fee would go on-chain (recommendation, not implemented)

The rule (ours, not from the papers; see `lvr_sim.py`): `fee = clamp(eta* * sigma_hat * sqrt(dt/2), 5 bp, 100 bp)`, with eta* set so the fee is 30 bp at 5%/day volatility.
Motivation: Theorems 3 and 4 of Milionis, Moallemi, Roughgarden (arXiv:2305.14604v2) say arbitrageurs keep a share `P_trade = 1/(1+eta)` of LVR, `eta = gamma/(sigma*sqrt(dt/2))`. Holding eta fixed keeps that share fixed as volatility moves.

## Why the current path cannot do it
- `AMMPair.setFee(uint16)` needs `FEE_SETTER_ROLE`, held only by the Timelock (ARCHITECTURE 4.6). One change is a full governance cycle: voting delay + voting period + Timelock delay. In our QA run on Anvil that was propose at block 28, executed at block 67; on Sepolia the parameters are 1 + 25 blocks + 120 s, several minutes. Volatility changes faster than that.
- `MAX_FEE_BPS = 100` is a constant in `AMMPair`; the rule's clamp already respects it (at 20%/day the rule wants 120 bp and is clamped to 100 bp in the simulation).
- Fee granularity is 1 bp (`uint16` bps).

## Options
1. **Bounded keeper (recommended).** Add a `FEE_KEEPER_ROLE` that may call `setFee` only inside `[feeMin, feeMax]`, by at most `maxStep` per call and at most once per `minInterval`. Governance (Timelock) sets the bounds and the role holder; the keeper (a backend job) computes `sigma_hat` from an external price and posts the fee. Worst case of a compromised keeper is limited to the governed band. Cost: an `AMMPair` access-control change, so the `interface-change` process and an ARCHITECTURE update apply (interface-v1 is frozen).
2. **Pair computes sigma_hat itself.** Not recommended. Our simulation (`pool` rule in `results.csv`) shows that a volatility estimate taken only from the pool's own price is biased low: the no-trade band hides most of the price movement, so the rule sets about half the intended fee (14 bp instead of 30 bp at 5%/day). It would also need a price accumulator, and TWAP oracles are out of scope (ARCHITECTURE section 12).
3. **Governance only (today).** Governance picks one static fee per period, informed by this analysis. No code change.

## Parameters per chain
`sqrt(dt/2)` uses the block time: Anvil 2 s vs Sepolia/Ethereum 12 s. The same eta* gives a fee 2.45 times smaller at 2 s, so eta* must be set per chain.

## Open points
- The noise-volume elasticity is unknown (the papers do not give it; results.csv covers eps = 0, 1, 2) and decides whether the rule helps. It should be measured on real pool data before any deployment.
- The keeper reads an external price, which adds a trust assumption that the current design does not have.
