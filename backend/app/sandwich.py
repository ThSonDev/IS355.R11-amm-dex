"""Sandwich-attack model for AMMPair/AMMRouter (integer math identical to AMMRouter._amountOut).

Source: Zhou, Qin, Torres, Le, Gervais, "High-Frequency Trading on Decentralized On-Chain Exchanges",
arXiv 2009.14021v1 (equation and section numbers below are those of v1).
Attack = taker sandwich, Appendix A-A Eq. 6-14: front-run TA1 (tokenIn -> tokenOut), victim TV, back-run TA2
(tokenOut -> tokenIn); profit = back-run output - front-run input (Eq. 14), in tokenIn.
The victim's tolerance is an output floor `min_out` (paper III-C/Fig. 3): A may push TV down to that floor, no further.
"""
from dataclasses import dataclass

BPS = 10_000
PPM = 1_000_000
MAX_TOL_PPM = 500_000  # 50%: search ceiling for the safe tolerance
_HI_CAP = 1 << 160  # stops the bracket search when the floor is 0 (victim accepts anything)


def amount_out(amount_in: int, r_in: int, r_out: int, fee_bps: int) -> int:
    """Same expression as AMMRouter._amountOut (fee on the input, Eq. 4/7 with cx = in * feeBps / 10000, cy = 0)."""
    with_fee = amount_in * (BPS - fee_bps)
    return with_fee * r_out // (r_in * BPS + with_fee)


def min_out_for(clean_out: int, tol_ppm: int) -> int:
    """Floor from a tolerance, same rounding as the frontend's minimumReceived (floor(out * (1 - s)))."""
    return clean_out * (PPM - tol_ppm) // PPM


@dataclass(frozen=True)
class Attack:
    front: int = 0  # TA1 input (tokenIn)
    front_out: int = 0  # TA1 output (tokenOut), also the TA2 input
    victim_out: int = 0  # what the victim receives under attack
    back_out: int = 0  # TA2 output (tokenIn)
    profit: int = 0  # gross, tokenIn units, Eq. 14
    clean_out: int = 0  # what the victim receives without attack
    victim_loss: int = 0  # clean_out - victim_out (tokenOut)


def _run(a: int, v: int, r_in: int, r_out: int, fee: int) -> Attack:
    ya = amount_out(a, r_in, r_out, fee)
    r_in1, r_out1 = r_in + a, r_out - ya
    vo = amount_out(v, r_in1, r_out1, fee)
    back = amount_out(ya, r_out1 - vo, r_in1 + v, fee)
    clean = amount_out(v, r_in, r_out, fee)
    return Attack(a, ya, vo, back, back - a, clean, clean - vo)


def best_attack(victim_in: int, r_in: int, r_out: int, fee_bps: int, min_out: int, window: int = 64) -> Attack:
    """Paper V "Computing the adversarial transactions": binary search the largest front-run o^ that keeps the victim
    at or above min_out, then look just below it because integer division can make a smaller o as good (the paper
    uses a ternary search for this). Returns the no-attack result when no profitable front-run exists.
    shortcut: window scan instead of ternary search; profit rises with o up to o^ (paper V), so the window is enough."""
    clean = amount_out(victim_in, r_in, r_out, fee_bps)
    none = Attack(clean_out=clean, victim_out=clean)
    if clean == 0 or clean < min_out:  # victim reverts anyway, or accepts nothing
        return none

    def ok(a: int) -> bool:
        return _run(a, victim_in, r_in, r_out, fee_bps).victim_out >= min_out

    hi = 1
    while hi < _HI_CAP and ok(hi):
        hi *= 2
    lo = hi // 2  # ok(lo) holds (lo = 0 is the clean case); hi fails or hit the cap
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    best = none
    for a in range(max(1, lo - window), lo + 1):
        r = _run(a, victim_in, r_in, r_out, fee_bps)
        if r.profit > best.profit or (r.profit == best.profit and r.profit > 0):
            best = r
    return best


def safe_tolerance_ppm(victim_in: int, r_in: int, r_out: int, fee_bps: int, cost: int) -> int:
    """Largest tolerance (ppm of the output) at which the attacker's gross profit is still <= cost (tokenIn units).
    shortcut: bisection assumes profit grows with tolerance (paper IV-C); capped at MAX_TOL_PPM."""
    clean = amount_out(victim_in, r_in, r_out, fee_bps)

    def profit(t: int) -> int:
        return best_attack(victim_in, r_in, r_out, fee_bps, min_out_for(clean, t)).profit

    if profit(MAX_TOL_PPM) <= cost:
        return MAX_TOL_PPM
    lo, hi = 0, MAX_TOL_PPM
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if profit(mid) > cost else (mid, hi)
    return lo
