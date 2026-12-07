import re
import secrets
import time
from typing import Callable

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import APIRouter, HTTPException

from backend.app.chain.contracts import get_contract
from backend.app.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])

NONCE_TTL_SECONDS = 300
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
TX_HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
SIGNATURE_RE = re.compile(r"^0x[0-9a-fA-F]{130}$")

# shortcut: nonces live in memory and vanish on restart; fine for a single-laptop demo, use a DB if the backend ever scales out.
_nonces: dict[str, dict] = {}
now: Callable[[], float] = time.time  # tests replace this clock


def build_auth_message(domain: str, purpose: str, chain_id: int, subject: str, nonce: str, expires_at: str) -> str:
    return (
        "IS355 AMM DEX Authorization\n"
        f"domain: {domain}\npurpose: {purpose}\nchainId: {chain_id}\n"
        f"subject: {subject}\nnonce: {nonce}\nexpiresAt: {expires_at}"
    )


@router.get("/nonce")
def issue_nonce() -> dict:
    t = now()
    for n in [n for n, v in _nonces.items() if v["expires_at_epoch"] < t]:
        del _nonces[n]
    nonce = secrets.token_hex(16)
    expires_at = time.strftime(TIME_FORMAT, time.gmtime(t + NONCE_TTL_SECONDS))
    _nonces[nonce] = {"expires_at": expires_at, "expires_at_epoch": t + NONCE_TTL_SECONDS, "used": False}
    return {"nonce": nonce, "expiresAt": expires_at}


def verify_auth(domain: str, purpose: str, subject: str, nonce: str, expires_at: str, signature: str) -> str:
    """Shared check of both POST endpoints (API-BE21 section 3). Returns the signer address or raises 401."""
    if domain not in [d.strip() for d in settings.auth_domains.split(",")]:
        raise HTTPException(401, "bad domain")
    entry = _nonces.get(nonce)
    if entry is None:
        raise HTTPException(401, "unknown nonce")
    if entry["used"]:
        raise HTTPException(401, "nonce used")
    if expires_at != entry["expires_at"] or entry["expires_at_epoch"] <= now():
        raise HTTPException(401, "nonce expired")
    entry["used"] = True  # burned before any permission check, so a 403 still consumes it
    message = build_auth_message(domain, purpose, settings.chain_id, subject, nonce, expires_at)
    try:
        return Account.recover_message(encode_defunct(text=message), signature=signature)
    except Exception:
        raise HTTPException(401, "bad signature") from None


def default_receipt_lookup(tx_hash: str) -> tuple[str, str]:
    cid, trader, _ = get_contract("DEXRegistry").functions.getReceipt(bytes.fromhex(tx_hash[2:])).call()
    return cid, trader


def default_auditor_lookup(address: str) -> bool:
    registry = get_contract("DEXRegistry")
    return registry.functions.hasRole(registry.functions.AUDITOR_ROLE().call(), address).call()


def default_votes_lookup(address: str) -> tuple[int, int]:
    votes = get_contract("DEXToken").functions.getVotes(address).call()
    return votes, get_contract("DEXGovernor").functions.proposalThreshold().call()


# The chain reads are module attributes so tests can inject fakes without a chain (same pattern as tx_sender_lookup).
receipt_lookup: Callable[[str], tuple[str, str]] = default_receipt_lookup
auditor_lookup: Callable[[str], bool] = default_auditor_lookup
votes_lookup: Callable[[str], tuple[int, int]] = default_votes_lookup
