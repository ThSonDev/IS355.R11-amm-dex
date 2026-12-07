import json
import logging
import re
from pathlib import Path
from typing import Callable, Optional

from fastapi import APIRouter, HTTPException

from backend.app.chain.contracts import get_contract
from backend.app.config import settings
from backend.app.sandwich import amount_out, best_attack, min_out_for, safe_tolerance_ppm

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sandwich", tags=["sandwich"])

ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
COSTS = {"0.05": 2, "0.5": 1}  # attacker cost G = 5 * 10^-k tokenIn units: no invented prices (RES-A spec)


def default_pool_lookup(token_in: str) -> Optional[dict]:
    """Pool as seen from token_in, or None when token_in is not TokenA/TokenB of the deployments file."""
    contracts = json.loads(Path(settings.deployments_path).read_text(encoding="utf-8"))["contracts"]
    a, b = contracts["TokenA"]["address"], contracts["TokenB"]["address"]
    pair = get_contract("AMMPair")
    r0, r1 = pair.functions.getReserves().call()  # r0 = TokenA, r1 = TokenB, same mapping as AMMRouter._direction
    if token_in.lower() == a.lower():
        r_in, r_out, token_out, token = r0, r1, b, "TokenA"
    elif token_in.lower() == b.lower():
        r_in, r_out, token_out, token = r1, r0, a, "TokenB"
    else:
        return None
    return {
        "tokenIn": contracts[token]["address"], "tokenOut": token_out, "rIn": r_in, "rOut": r_out,
        "feeBps": pair.functions.feeBps().call(), "decimals": get_contract(token).functions.decimals().call(),
    }


pool_lookup: Callable[[str], Optional[dict]] = default_pool_lookup  # tests replace it


@router.get("/check")
def check_sandwich(tokenIn: str = "", amountIn: str = "", slippageBps: str = "") -> dict:
    """What a sandwich attacker could take from this swap, and the largest tolerance that makes it unprofitable.
    Model: arXiv 2009.14021v1 Appendix A-A (see backend/app/sandwich.py)."""
    if not ADDRESS_RE.match(tokenIn):
        raise HTTPException(400, "tokenIn must be a 0x address")
    if not (amountIn.isascii() and amountIn.isdigit() and 0 < int(amountIn) < 2**256):
        raise HTTPException(400, "amountIn must be a positive integer (raw units)")
    if not (slippageBps.isascii() and slippageBps.isdigit() and int(slippageBps) <= 5000):
        raise HTTPException(400, "slippageBps must be an integer 0..5000")
    amount, bps = int(amountIn), int(slippageBps)
    try:
        pool = pool_lookup(tokenIn)
    except Exception as exc:
        logger.warning("pool read failed: %s", exc)
        raise HTTPException(502, "chain unavailable") from exc
    if pool is None:
        raise HTTPException(400, "tokenIn is not TokenA or TokenB")
    r_in, r_out, fee = pool["rIn"], pool["rOut"], pool["feeBps"]
    if r_in == 0 or r_out == 0:
        raise HTTPException(400, "empty pool")

    clean = amount_out(amount, r_in, r_out, fee)
    attack = best_attack(amount, r_in, r_out, fee, min_out_for(clean, bps * 100))
    costs = []
    for label, k in COSTS.items():
        raw = 5 * 10 ** (pool["decimals"] - k)
        costs.append({
            "cost": label,
            "netProfit": str(attack.profit - raw),
            "attackProfitable": attack.profit > raw,
            "safeToleranceBps": safe_tolerance_ppm(amount, r_in, r_out, fee, raw) / 100,  # ppm -> bps
        })
    return {
        "tokenIn": pool["tokenIn"], "tokenOut": pool["tokenOut"], "amountIn": str(amount), "slippageBps": bps,
        "feeBps": fee, "reserveIn": str(r_in), "reserveOut": str(r_out), "decimals": pool["decimals"],
        "expectedOut": str(clean), "minOut": str(min_out_for(clean, bps * 100)),
        "attack": {"frontRun": str(attack.front), "grossProfit": str(attack.profit), "victimLoss": str(attack.victim_loss)},
        "costs": costs,
    }
