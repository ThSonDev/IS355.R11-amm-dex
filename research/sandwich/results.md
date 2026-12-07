Source model: Zhou et al., arXiv 2009.14021v1 (equation numbers are v1). Pool for Tables 2-3: 10000 TKA / 10000 TKB, feeBps 30. Profit = gross, tokenIn (TKA) units, gas excluded.

## Table 1: paper vs this implementation (Fig. 5 caption, IV-A b)

| Quantity | Paper | Ours |
|---|---|---|
| TA1 input (ETH) | 18.59 | 18.59 |
| TA1 output (SAI) | 2,754.32 | 2,754.32 |
| TA2 output (ETH) | 18.68 | 18.68 |
| Net profit, 0.01 ETH cost (ETH) | 0.08 | 0.08 |
| Min. profitable victim input (ETH) | 24.26 | 24.26 |

## Table 2: model vs on-chain (Anvil), victim TKA -> TKB

| Victim TKA | Tol. % | Front-run TKA | Attacker profit TKA (model = chain) | Victim loss TKB (model = chain) | Gas TA1 / TA2 | Order | Exact |
|---|---|---|---|---|---|---|---|
| 100 | 0.5 | 25.26 | 0.3510 | 0.4936 | 114337 / 114499 | TA1>TV>TA2 | True |
| 100 | 1 | 50.70 | 0.7016 | 0.9872 | 114337 / 114499 | TA1>TV>TA2 | True |
| 100 | 2 | 102.18 | 1.4016 | 1.9743 | 114337 / 114499 | TA1>TV>TA2 | True |
| 100 | 5 | 261.47 | 3.4914 | 4.9358 | 114325 / 114487 | TA1>TV>TA2 | True |
| 100 | 10 | 544.43 | 6.9390 | 9.8716 | 114337 / 114499 | TA1>TV>TA2 | True |
| 500 | 0.5 | 25.74 | 2.4547 | 2.3741 | 114337 / 114499 | TA1>TV>TA2 | True |
| 500 | 1 | 51.68 | 4.9077 | 4.7483 | 114337 / 114499 | TA1>TV>TA2 | True |
| 500 | 2 | 104.15 | 9.8092 | 9.4966 | 114337 / 114499 | TA1>TV>TA2 | True |
| 500 | 5 | 266.51 | 24.4756 | 23.7415 | 114337 / 114499 | TA1>TV>TA2 | True |
| 500 | 10 | 554.94 | 48.7925 | 47.4830 | 114337 / 114499 | TA1>TV>TA2 | True |
| 1000 | 0.5 | 26.33 | 5.3064 | 4.5331 | 114325 / 114475 | TA1>TV>TA2 | True |
| 1000 | 1 | 52.85 | 10.6072 | 9.0661 | 114325 / 114487 | TA1>TV>TA2 | True |
| 1000 | 2 | 106.51 | 21.1921 | 18.1322 | 114337 / 114499 | TA1>TV>TA2 | True |
| 1000 | 5 | 272.55 | 52.8132 | 45.3305 | 114337 / 114499 | TA1>TV>TA2 | True |
| 1000 | 10 | 567.53 | 105.0722 | 90.6611 | 114337 / 114499 | TA1>TV>TA2 | True |

## Table 3: largest tolerance with attacker gross profit <= G (G in TKA, single adversary)

| Victim TKA | s* at G=0.05 | s* at G=0.5 |
|---|---|---|
| 100 | 0.0711% | 0.7123% |
| 500 | 0.0101% | 0.1018% |
| 1000 | 0.0047% | 0.0470% |

## Table 4: zero tolerance on-chain (paper App. C-A-1)

Victim 500 TKA with floor = exact quote: bot's best profit 0.0 TKA (no sandwich). One unit of unrelated front-running makes the victim tx revert (status 0): it keeps its tokens and pays gas only.

