"""Sandwich-attack reproduction on a separate Anvil (arXiv 2009.14021v1, Fig. 2 pipeline).

  anvil --port 9545 --order fees           # then Deploy.s.sol + Seed.s.sol + scripts/export-deployments.py --chain anvil
  python -m research.sandwich.run [--rpc http://127.0.0.1:9545]

Per cell (victim input v, tolerance s): victim swap sits pending (automine off), the bot reads the pool, decodes the
victim tx, computes the attack with backend.app.sandwich, sends TA1 with a higher and TA2 with a lower gas price
(paper VI-A: +1/-1 wei decides the order), one block is mined, and balances are compared with the model exactly.
Writes results.csv and results.md next to this file.
"""
import argparse
import csv
import json
from pathlib import Path

from eth_account import Account
from web3 import Web3

from backend.app.config import settings
from backend.app.sandwich import amount_out, best_attack, min_out_for, safe_tolerance_ppm

E = 10**18
HERE = Path(__file__).parent
VICTIMS = (100, 500, 1000)  # TKA
TOLERANCES_PCT = (0.5, 1, 2, 5, 10)
GAS_PRICE = 10**10  # 10 gwei: only the +1/-1 wei ordering matters, not the level
GAS_LIMIT = 400_000  # explicit: estimation of TA2 would fail before TA1 is mined
MNEMONIC = "test test test test test test test test test test test junk"  # public Anvil mnemonic
VICTIM_IDX, ATTACKER_IDX = 2, 3


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc", default="http://127.0.0.1:9545")
    args = ap.parse_args()
    w3 = Web3(Web3.HTTPProvider(args.rpc))
    assert w3.eth.chain_id == 31337, "expected a local Anvil"
    dep = json.loads(Path(settings.deployments_path).read_text())["contracts"]
    c = {n: w3.eth.contract(address=dep[n]["address"], abi=dep[n]["abi"]) for n in ("AMMRouter", "AMMPair", "TokenA", "TokenB")}
    Account.enable_unaudited_hdwallet_features()
    victim, attacker = (Account.from_mnemonic(MNEMONIC, account_path=f"m/44'/60'/0'/0/{i}") for i in (VICTIM_IDX, ATTACKER_IDX))
    tka, tkb, router = c["TokenA"], c["TokenB"], c["AMMRouter"]
    router_addr = router.address

    def send(acct, fn, gas_price):
        tx = fn.build_transaction({
            "from": acct.address, "gas": GAS_LIMIT, "gasPrice": gas_price, "chainId": 31337,
            "nonce": w3.eth.get_transaction_count(acct.address, "pending"),
        })
        return w3.eth.send_raw_transaction(acct.sign_transaction(tx).raw_transaction)

    def swap(acct, token_in, amount_in, min_out, gas_price):
        deadline = w3.eth.get_block("latest")["timestamp"] + 3600
        return send(acct, router.functions.swapTokens(token_in, amount_in, min_out, acct.address, deadline), gas_price)

    def rpc(method, *params):
        return w3.provider.make_request(method, list(params))["result"]

    assert tuple(c["AMMPair"].functions.getReserves().call()) == (10_000 * E, 10_000 * E), "dirty chain: restart Anvil, redeploy and seed"
    rpc("evm_setAutomine", True)
    for acct in (victim, attacker):
        for t in (tka, tkb):
            send(acct, t.functions.approve(router_addr, 2**256 - 1), GAS_PRICE)
    base = rpc("evm_snapshot")

    def run_cell(v: int, tol_ppm: int, attack_on: bool) -> dict:
        nonlocal base
        rpc("evm_revert", base)
        base = rpc("evm_snapshot")
        rpc("evm_setAutomine", False)
        r_in, r_out = c["AMMPair"].functions.getReserves().call()  # TokenA is token0, same as AMMRouter._direction
        fee = c["AMMPair"].functions.feeBps().call()
        quote = router.functions.getAmountOut(tka.address, v).call()
        floor = min_out_for(quote, tol_ppm)
        a0, v0 = tka.functions.balanceOf(attacker.address).call(), tkb.functions.balanceOf(victim.address).call()
        hashes = {"TV": swap(victim, tka.address, v, floor, GAS_PRICE)}
        plan = None
        if attack_on:
            # the bot: find the pending victim swap in the mempool, decode it, compute the sandwich
            for sender in rpc("txpool_content")["pending"].values():
                for tx in sender.values():
                    if tx["to"] and tx["to"].lower() == router_addr.lower():
                        _, p = router.decode_function_input(tx["input"])
                        plan = best_attack(p["amountIn"], r_in, r_out, fee, p["amountOutMin"])
            if plan and plan.profit > 0:
                hashes["TA1"] = swap(attacker, tka.address, plan.front, 0, GAS_PRICE + 1)
                hashes["TA2"] = swap(attacker, tkb.address, plan.front_out, plan.front, GAS_PRICE - 1)  # floor = principal
        rpc("evm_mine")
        rc = {k: w3.eth.get_transaction_receipt(h) for k, h in hashes.items()}
        assert all(r["status"] == 1 for r in rc.values()), {k: r["status"] for k, r in rc.items()}
        order = [k for k, _ in sorted(rc.items(), key=lambda kv: (kv[1]["blockNumber"], kv[1]["transactionIndex"]))]
        assert order in (["TV"], ["TA1", "TV", "TA2"]), order
        return {
            "quote": quote, "plan": plan, "order": order, "gas": {k: r["gasUsed"] for k, r in rc.items()},
            "attacker_gain": tka.functions.balanceOf(attacker.address).call() - a0,
            "victim_out": tkb.functions.balanceOf(victim.address).call() - v0,
        }

    rows = []
    for v in VICTIMS:
        for pct in TOLERANCES_PCT:
            tol = int(pct * 10_000)
            clean = run_cell(v * E, tol, attack_on=False)
            hit = run_cell(v * E, tol, attack_on=True)
            plan = hit["plan"]
            assert clean["victim_out"] == clean["quote"]
            row = {
                "victim_tka": v, "tolerance_pct": pct, "front_run_tka": plan.front / E,
                "model_profit_tka": plan.profit / E, "measured_profit_tka": hit["attacker_gain"] / E,
                "model_victim_loss_tkb": plan.victim_loss / E, "measured_victim_loss_tkb": (clean["victim_out"] - hit["victim_out"]) / E,
                "gas_ta1": hit["gas"]["TA1"], "gas_ta2": hit["gas"]["TA2"], "gas_victim": hit["gas"]["TV"],
                "order": ">".join(hit["order"]),
                "exact_match": plan.profit == hit["attacker_gain"] and plan.victim_loss == clean["victim_out"] - hit["victim_out"],
            }
            rows.append(row)
            print(row)
    # defense evidence (paper App. C-A-1): floor = exact quote -> the bot finds nothing to take; a forced front-run
    # (not profit-seeking) makes the victim revert, i.e. the victim keeps its funds and pays only gas
    rpc("evm_revert", base)
    base = rpc("evm_snapshot")
    rpc("evm_setAutomine", False)
    r_in, r_out = c["AMMPair"].functions.getReserves().call()
    fee = c["AMMPair"].functions.feeBps().call()
    quote = router.functions.getAmountOut(tka.address, 500 * E).call()
    zero = best_attack(500 * E, r_in, r_out, fee, quote)
    tv = swap(victim, tka.address, 500 * E, quote, GAS_PRICE)
    swap(attacker, tka.address, 1 * E, 0, GAS_PRICE + 1)
    rpc("evm_mine")
    defense = {"tolerance_pct": 0, "bot_profit_tka": zero.profit / E, "victim_status_after_forced_front_run": w3.eth.get_transaction_receipt(tv)["status"]}
    assert zero.profit == 0 and defense["victim_status_after_forced_front_run"] == 0, defense
    print(defense)
    rpc("evm_revert", base)  # leave the chain as the run found it, so the script can be run again
    rpc("evm_setAutomine", True)
    with open(HERE / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    write_markdown(rows, defense, c["AMMPair"].functions.feeBps().call(), c["AMMPair"].functions.getReserves().call())


def write_markdown(rows: list, defense: dict, fee: int, reserves: tuple) -> None:
    paper = (int(7377.53 * E), int(1099040.91 * E))
    clean = amount_out(40 * E, *paper, 30)
    p = best_attack(40 * E, *paper, 30, min_out_for(clean, 5000))
    lo, hi = E, 100 * E
    while hi - lo > 1:
        mid = (lo + hi) // 2
        c = amount_out(mid, *paper, 30)
        lo, hi = (lo, mid) if best_attack(mid, *paper, 30, min_out_for(c, 5000)).profit > E // 100 else (mid, hi)
    out = [
        "Source model: Zhou et al., arXiv 2009.14021v1 (equation numbers are v1). Pool for Tables 2-3: "
        f"{reserves[0] // E} TKA / {reserves[1] // E} TKB, feeBps {fee}. Profit = gross, tokenIn (TKA) units, gas excluded.\n",
        "## Table 1: paper vs this implementation (Fig. 5 caption, IV-A b)\n",
        "| Quantity | Paper | Ours |", "|---|---|---|",
        f"| TA1 input (ETH) | 18.59 | {p.front / E:.2f} |", f"| TA1 output (SAI) | 2,754.32 | {p.front_out / E:,.2f} |",
        f"| TA2 output (ETH) | 18.68 | {p.back_out / E:.2f} |", f"| Net profit, 0.01 ETH cost (ETH) | 0.08 | {(p.profit - E // 100) / E:.2f} |",
        f"| Min. profitable victim input (ETH) | 24.26 | {hi / E:.2f} |\n",
        "## Table 2: model vs on-chain (Anvil), victim TKA -> TKB\n",
        "| Victim TKA | Tol. % | Front-run TKA | Attacker profit TKA (model = chain) | Victim loss TKB (model = chain) | Gas TA1 / TA2 | Order | Exact |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(f"| {r['victim_tka']} | {r['tolerance_pct']} | {r['front_run_tka']:.2f} | {r['measured_profit_tka']:.4f} | "
                   f"{r['measured_victim_loss_tkb']:.4f} | {r['gas_ta1']} / {r['gas_ta2']} | {r['order']} | {r['exact_match']} |")
    out += ["", "## Table 3: largest tolerance with attacker gross profit <= G (G in TKA, single adversary)\n",
            "| Victim TKA | s* at G=0.05 | s* at G=0.5 |", "|---|---|---|"]
    r_in, r_out = reserves
    for v in VICTIMS:
        s = [safe_tolerance_ppm(v * E, r_in, r_out, fee, g) / 1e4 for g in (E // 20, E // 2)]
        out.append(f"| {v} | {s[0]:.4f}% | {s[1]:.4f}% |")
    out += ["", "## Table 4: zero tolerance on-chain (paper App. C-A-1)\n",
            f"Victim 500 TKA with floor = exact quote: bot's best profit {defense['bot_profit_tka']} TKA (no sandwich). "
            "One unit of unrelated front-running makes the victim tx revert (status 0): it keeps its tokens and pays gas only.\n"]
    (HERE / "results.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
