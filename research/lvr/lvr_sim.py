"""LVR and fee simulation for a constant-product pool (stdlib only).

  python research/lvr/lvr_sim.py --check [--quick]   self-check against the papers, then exit
  python research/lvr/lvr_sim.py                     full comparison -> results.csv, results.svg

Papers (read in full; equation numbers are those of these versions):
  [LVR] Milionis, Moallemi, Roughgarden, Zhang, arXiv:2208.06046v6   (eq 8, eq 19: LVR rate = sigma^2/8 * V)
  [FEE] Milionis, Moallemi, Roughgarden, arXiv:2305.14604v2          (Lemma 2, Corollary 2)
Model = [FEE] sec 2-3: external price GBM with mu = sigma^2/2 (their Assumption 2), Poisson blocks (rate 1/12 s), a
myopic arbitrageur per block who trades the pool back to the edge of the no-trade band |ln(P/P_pool)| <= gamma.
Fees are paid to the LPs outside the curve, in the numeraire ([FEE] eq 4-5).
Ours, not in the papers: the dynamic fee rule, the noise-volume elasticity eps, the volatility estimators.
"""
import argparse, csv, math, random, sys
from concurrent.futures import ProcessPoolExecutor

DAY = 86400.0
LAM = 1 / 12.0                    # blocks per second ([FEE] lambda); mean block time 12 s
F0 = 0.003                        # static fee, 30 bp (Uniswap v2, our default feeBps)
F_MIN, F_MAX = 0.0005, 0.01       # dynamic-rule clamp: 5 bp .. 100 bp (our MAX_FEE_BPS)
SIGMA_REF = 0.05                  # per day; eta* is set so the dynamic fee equals F0 at this volatility
WINDOW = 300                      # blocks (1 hour) of the trailing realized-volatility estimate
NU = 0.3                          # noise volume per day as a fraction of pool value at fee F0 (our assumption)
EPS = (0.0, 1.0, 2.0)             # noise volume elasticity: volume ~ (F0/f)^eps (our assumption)
SIGMAS = (0.025, 0.05, 0.10, 0.20)  # per day
BATCHES = 40
ETA = math.log(1 + F0) / (SIGMA_REF / math.sqrt(DAY) * math.sqrt(1 / LAM / 2))  # [FEE] sec 1.2: eta = gamma/(sigma sqrt(dt/2))


def sigma_of(scn, t):
    """Per-day volatility at time t (s) in scenario scn: a number, or 'regime' = 5%/day and 20%/day alternating daily."""
    return scn if scn != "regime" else (0.05 if int(t / DAY) % 2 == 0 else 0.20)


def dyn_fee(sig_hat_sec):
    """Our rule: hold eta = gamma/(sigma sqrt(dt/2)) at eta*, then clamp to [F_MIN, F_MAX]."""
    g = ETA * sig_hat_sec * math.sqrt(1 / LAM / 2)
    return min(max(math.expm1(g), F_MIN), F_MAX)


def simulate(scn, rule, n_blocks, seed, fixed_fee=None):
    """rule: 'static' | 'true' (dynamic, true sigma) | 'est' (dynamic, external-price realized vol) | 'pool' (dynamic, pool-price
    realized vol). fixed_fee overrides everything (used by the checks). Returns per-batch rates, per day per unit of V."""
    rnd = random.Random(seed)
    L = 1.0
    x, y = 1.0, 1.0                              # reserves, x*y = L^2, pool price y/x
    lnP, t = 0.0, 0.0
    f = F0 if fixed_fee is None else fixed_fee
    sig0 = SIGMA_REF / math.sqrt(DAY)
    ring_r, ring_dt = [sig0 * sig0 * 12] * WINDOW, [12.0] * WINDOW  # warm-up: pretend the window saw sigma_ref
    s_r, s_dt, k = sum(ring_r), sum(ring_dt), 0
    nb = n_blocks // BATCHES
    out = {key: [0.0] * BATCHES for key in ("arb", "fee", "nt0", "nt1", "nt2", "dt", "trades", "f")}
    for b in range(BATCHES):
        arb = fee = dt_sum = fsum = 0.0
        nt = [0.0, 0.0, 0.0]
        trades = 0
        for _ in range(nb):
            dt = rnd.expovariate(LAM)
            sig = sigma_of(scn, t + dt) / math.sqrt(DAY)
            r = sig * math.sqrt(dt) * rnd.gauss(0.0, 1.0)  # mu = sigma^2/2 -> log price has no drift
            lnP += r
            t += dt
            P = math.exp(lnP)
            V = 2 * L * math.sqrt(P)
            eg = 1 + f
            g = math.log(eg)
            z = lnP - math.log(y / x)
            pool_r = 0.0
            if z > g or z < -g:
                Pn = P * math.exp(-g if z > 0 else g)           # band edge ([FEE] Lemma 2)
                s = math.sqrt(Pn)
                xn, yn = L / s, L * s
                if z > 0:
                    dx, dy = x - xn, yn - y                     # arbitrageur buys risky from the pool
                    profit, f_paid = P * dx - eg * dy, (eg - 1) * dy
                else:
                    dx, dy = xn - x, y - yn                     # arbitrageur sells risky to the pool
                    profit, f_paid = dy - eg * P * dx, (eg - 1) * P * dx
                if profit < -1e-12 * V:
                    raise AssertionError("arbitrageur trade lost money")
                pool_r = math.log(yn / xn) - math.log(y / x)
                x, y = xn, yn
                arb += profit / V
                fee += f_paid / V
                trades += 1
            # noise traders: expected fee income, volume ~ NU*(F0/f)^eps per day ([FEE] sec 7.3: noise fees are exogenous)
            if f > 0:                                           # f * (F0/f)^eps for eps = 0, 1, 2
                nt[0] += NU * dt / DAY * f
                nt[1] += NU * dt / DAY * F0
                nt[2] += NU * dt / DAY * F0 * F0 / f
            dt_sum += dt
            fsum += f
            if fixed_fee is None and rule != "static":
                if rule == "true":
                    sh = sig
                else:
                    rr = r if rule == "est" else pool_r
                    s_r += rr * rr - ring_r[k]
                    s_dt += dt - ring_dt[k]
                    ring_r[k], ring_dt[k] = rr * rr, dt
                    k = (k + 1) % WINDOW
                    sh = math.sqrt(s_r / s_dt)
                f = dyn_fee(sh)
        for key, val in (("arb", arb), ("fee", fee), ("nt0", nt[0]), ("nt1", nt[1]), ("nt2", nt[2])):
            out[key][b] = val / dt_sum * DAY          # per day, per unit of V
        out["dt"][b], out["trades"][b], out["f"][b] = dt_sum, trades / nb, fsum / nb
    if abs(x * y - L * L) > 1e-9:
        raise AssertionError("x*y drifted from L^2")
    return out


def mean_se(v):
    m = sum(v) / len(v)
    return m, math.sqrt(sum((a - m) ** 2 for a in v) / (len(v) - 1) / len(v))


def cor2(sig_day, gamma):
    """[FEE] Corollary 2 (p.16), per day per unit of V; sigma, lambda in the same time unit."""
    s, lam = sig_day / math.sqrt(DAY), LAM
    a = s * s / 8
    pt = 1 / (1 + math.sqrt(2 * lam) * gamma / s)
    arb = a * pt * math.exp(gamma / 2) / (1 - a / lam)
    if gamma == 0:
        return arb * DAY, 0.0
    fee = a * (math.exp(gamma / 2) - math.exp(-gamma / 2)) / gamma / ((1 + s / (math.sqrt(2 * lam) * gamma)) * (1 + s / (2 * math.sqrt(2 * lam))))
    return arb * DAY, fee * DAY


def check(n_blocks):
    sig = 0.05
    for f in (0.0, F0):
        o = simulate(sig, "static", n_blocks, 1, fixed_fee=f)
        arb_ref, fee_ref = cor2(sig, math.log(1 + f))
        cases = [("ARB/V", o["arb"], arb_ref)]
        if f == 0:
            cases.append(("ARB/V vs sigma^2/8 [LVR eq 19]", o["arb"], (sig ** 2) / 8))
        else:
            cases.append(("FEE/V", o["fee"], fee_ref))
        for name, v, ref in cases:
            m, se = mean_se(v)
            ok = abs(m - ref) <= 3 * se
            print(f"fee {f * 1e4:>3.0f} bp  {name:<32} sim {m * 1e4:8.4f} +-{se * 1e4:.4f}  paper {ref * 1e4:8.4f} bp/day  {'ok' if ok else 'FAIL'}")
            assert ok, f"{name}: simulation disagrees with the paper"
    print("check passed")


def svg(rows, path):
    scns = [("2.5%", 0.025), ("5%", 0.05), ("10%", 0.10), ("20%", 0.20), ("regime", "regime")]
    rules = [("static", "#888"), ("true", "#e69f00"), ("est", "#0072b2"), ("pool", "#d55e00")]
    names = {"static": "static 30 bp", "true": "dynamic, true sigma", "est": "dynamic, sigma_hat (external, 1 h)", "pool": "dynamic, sigma_hat (pool price)"}
    get = {(r["scenario"], r["rule"], float(r["eps"])): float(r["net_bp_day"]) for r in rows}
    W, H, pw, ph, top, left = 1000, 420, 300, 280, 60, 50
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
             f'<text x="{W / 2}" y="20" text-anchor="middle" font-size="14">LP net result (noise fees + arbitrage fees - LVR), bp of pool value per day</text>']
    for pi, eps in enumerate(EPS):
        vals = [get[(s[1], r[0], eps)] for s in scns for r in rules]
        raw = (max(0, max(vals)) - min(0, min(vals))) / 4
        step = next(m * 10 ** math.floor(math.log10(raw)) for m in (1, 2, 5, 10) if m * 10 ** math.floor(math.log10(raw)) >= raw)
        lo, hi = math.floor(min(0, min(vals)) / step) * step, math.ceil(max(0, max(vals)) / step) * step
        sc = ph / (hi - lo)
        ox = left + pi * (pw + 20)
        yz = top + hi * sc
        parts.append(f'<text x="{ox + pw / 2}" y="{top - 12}" text-anchor="middle">noise elasticity eps = {eps:g}</text>')
        parts.append(f'<line x1="{ox}" y1="{yz}" x2="{ox + pw}" y2="{yz}" stroke="#000"/>')
        for ti in range(round((hi - lo) / step) + 1):   # y ticks
            v = lo + step * ti
            yy = top + (hi - v) * sc
            parts.append(f'<line x1="{ox - 3}" y1="{yy}" x2="{ox}" y2="{yy}" stroke="#000"/><text x="{ox - 5}" y="{yy + 4}" text-anchor="end">{v:.0f}</text>')
        gw = pw / len(scns)
        for gi, (lab, key) in enumerate(scns):
            bw = gw * 0.8 / len(rules)
            for ri, (rk, col) in enumerate(rules):
                v = get[(key, rk, eps)]
                x0 = ox + gi * gw + gw * 0.1 + ri * bw
                y0, h = (yz - v * sc, v * sc) if v >= 0 else (yz, -v * sc)
                parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{col}"/>')
            parts.append(f'<text x="{ox + gi * gw + gw / 2}" y="{top + ph + 16}" text-anchor="middle">{lab}</text>')
        parts.append(f'<text x="{ox + pw / 2}" y="{top + ph + 32}" text-anchor="middle">volatility, per day</text>')
    for i, (rk, col) in enumerate(rules):
        parts.append(f'<rect x="{left + i * 230}" y="{H - 24}" width="12" height="12" fill="{col}"/><text x="{left + i * 230 + 16}" y="{H - 14}">{names[rk]}</text>')
    parts.append("</svg>")
    open(path, "w").write("\n".join(parts))


def task(a):
    return (a[0], a[1], simulate(a[0], a[1], a[2], a[3]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--quick", action="store_true", help="smaller runs (self-check < 30 s)")
    ap.add_argument("--blocks", type=int, default=1_000_000)
    ap.add_argument("--out", default="research/lvr")
    a = ap.parse_args()
    if a.check:
        return check(240_000 if a.quick else 1_000_000)
    n = a.blocks // BATCHES * BATCHES
    jobs = [(s, r, n, 100 + i) for i, s in enumerate(list(SIGMAS) + ["regime"]) for r in ("static", "true", "est", "pool")]
    with ProcessPoolExecutor() as ex:
        res = {(s, r): o for s, r, o in ex.map(task, jobs)}
    rows = []
    for (s, r), o in res.items():
        base = res[(s, "static")]
        for e, key in zip(EPS, ("nt0", "nt1", "nt2")):
            net = [q - w for q, w in zip(o[key], o["arb"])]
            nets = [q - w for q, w in zip(base[key], base["arb"])]
            m, se = mean_se(net)
            d, dse = mean_se([p - q for p, q in zip(net, nets)])
            rows.append({"scenario": s, "rule": r, "eps": e, "blocks": n,
                         "arb_bp_day": mean_se(o["arb"])[0] * 1e4, "arbfee_bp_day": mean_se(o["fee"])[0] * 1e4,
                         "lvr_bp_day": (mean_se(o["arb"])[0] + mean_se(o["fee"])[0]) * 1e4,
                         "noise_fee_bp_day": mean_se(o[key])[0] * 1e4, "net_bp_day": m * 1e4, "net_se": se * 1e4,
                         "net_minus_static": d * 1e4, "net_minus_static_se": dse * 1e4,
                         "mean_fee_bp": mean_se(o["f"])[0] * 1e4, "trade_fraction": mean_se(o["trades"])[0]})
    with open(f"{a.out}/results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    svg(rows, f"{a.out}/results.svg")
    print(f"wrote {a.out}/results.csv and results.svg ({len(rows)} rows, {n} blocks per run)")


if __name__ == "__main__":
    sys.exit(main())
