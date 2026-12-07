"""Golden numbers come from arXiv 2009.14021v1 (Zhou et al.): Fig. 5 caption and Section IV-A b / Fig. 7."""
import pytest
from fastapi.testclient import TestClient

from backend.app.api import sandwich as api
from backend.app.main import app
from backend.app.sandwich import amount_out, best_attack, min_out_for, safe_tolerance_ppm

E = 10**18
PAPER = (int(7377.53 * E), int(1099040.91 * E))  # ETH/SAI pool at block 9M, Uniswap 0.3% fee = 30 bps
TOKEN_A, TOKEN_B = "0x" + "aa" * 20, "0x" + "bb" * 20


def attack(v, r_in, r_out, tol_ppm, fee=30):
    return best_attack(v, r_in, r_out, fee, min_out_for(amount_out(v, r_in, r_out, fee), tol_ppm))


def test_paper_fig5_example():
    a = attack(40 * E, *PAPER, tol_ppm=5000)  # victim 40 ETH, unexpected slippage 0.5%
    assert round(a.front / E, 2) == 18.59 and round(a.front_out / E, 2) == 2754.32 and round(a.back_out / E, 2) == 18.68
    assert round((a.profit - E // 100) / E, 2) == 0.08  # after the paper's 0.01 ETH tx cost


def test_paper_min_profitable_victim_input():
    lo, hi = 1 * E, 100 * E
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if attack(mid, *PAPER, tol_ppm=5000).profit > E // 100 else (mid, hi)
    assert round(hi / E, 2) == 24.26  # Fig. 7 / IV-A b


def test_attack_respects_victim_floor_and_is_maximal():
    r = 10_000 * E
    v = 500 * E
    floor = min_out_for(amount_out(v, r, r, 30), 20_000)  # 2%
    a = best_attack(v, r, r, 30, floor)
    assert a.victim_out >= floor and a.profit > 0 and a.victim_loss > 0
    # one more wei of front-run would break the floor: the search returns the exact maximum
    ya = amount_out(a.front + 1, r, r, 30)
    assert amount_out(v, r + a.front + 1, r - ya, 30) < floor


def test_no_attack_when_floor_unreachable_or_zero_tolerance():
    r = 10_000 * E
    clean = amount_out(100 * E, r, r, 30)
    assert best_attack(100 * E, r, r, 30, clean + 1).profit == 0  # victim would revert anyway
    assert best_attack(100 * E, r, r, 30, clean).profit == 0  # no room to move the price


def test_safe_tolerance_matches_spec_values_and_is_tight():
    r = 10_000 * E
    s = safe_tolerance_ppm(100 * E, r, r, 30, E // 2)
    assert round(s / 1e4, 2) == 0.71  # spec: v=100, G=0.5 TKA -> 0.71%
    assert attack(100 * E, r, r, s).profit <= E // 2 < attack(100 * E, r, r, s + 1).profit


def pool(token_in):
    if token_in.lower() == TOKEN_A:
        return {"tokenIn": TOKEN_A, "tokenOut": TOKEN_B, "rIn": 10_000 * E, "rOut": 10_000 * E, "feeBps": 30, "decimals": 18}
    return None


def test_endpoint_shape_and_validation(monkeypatch):
    monkeypatch.setattr(api, "pool_lookup", pool)
    c = TestClient(app)
    r = c.get("/sandwich/check", params={"tokenIn": TOKEN_A, "amountIn": str(500 * E), "slippageBps": "200"})
    assert r.status_code == 200
    j = r.json()
    assert j["feeBps"] == 30 and j["attack"]["grossProfit"] == str(attack(500 * E, 10_000 * E, 10_000 * E, 20_000).profit)
    assert [x["cost"] for x in j["costs"]] == ["0.05", "0.5"] and all(x["attackProfitable"] for x in j["costs"])
    assert j["costs"][1]["safeToleranceBps"] < 200  # a 2% tolerance is far above the safe one
    z = c.get("/sandwich/check", params={"tokenIn": TOKEN_A, "amountIn": str(500 * E), "slippageBps": "0"}).json()
    assert z["attack"]["grossProfit"] == "0"
    bad = [
        {"tokenIn": "0x12", "amountIn": "1", "slippageBps": "10"},
        {"tokenIn": TOKEN_B, "amountIn": "1", "slippageBps": "10"},  # not in deployments
        {"tokenIn": TOKEN_A, "amountIn": "0", "slippageBps": "10"},
        {"tokenIn": TOKEN_A, "amountIn": "-5", "slippageBps": "10"},
        {"tokenIn": TOKEN_A, "amountIn": "1", "slippageBps": "5001"},
        {"tokenIn": TOKEN_A, "amountIn": "1", "slippageBps": "x"},
        {"tokenIn": TOKEN_A, "amountIn": "1"},
    ]
    for p in bad:
        assert c.get("/sandwich/check", params=p).status_code == 400, p
    monkeypatch.setattr(api, "pool_lookup", lambda t: (_ for _ in ()).throw(RuntimeError("rpc")))
    assert c.get("/sandwich/check", params={"tokenIn": TOKEN_A, "amountIn": "1", "slippageBps": "1"}).status_code == 502
