import asyncio
import json
import logging
from pathlib import Path
from typing import Callable, Optional

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.api import auth
from backend.app.chain.client import get_web3
from backend.app.config import settings
from backend.app.crypto.receipt_crypto import derive_receipt_key

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/receipts", tags=["receipts"])


class MemoRequest(BaseModel):
    txHash: str = Field(..., pattern=r"^0x[a-fA-F0-9]{64}$")
    memo: str = Field(..., min_length=1, max_length=2000)
    signature: str = Field(..., min_length=10)


class MemoStore:
    """Lưu memo trong bộ nhớ + file JSON để không mất khi khởi động lại, kèm asyncio.Event báo thức listener."""

    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path or (Path(settings.data_dir) / "memos.json")
        self._memos: dict[str, str] = {}
        self._events: dict[str, asyncio.Event] = {}
        self._load()

    def _load(self) -> None:
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._memos = {k.lower(): str(v) for k, v in data.items()}
            except Exception as exc:
                logger.warning("Không đọc được file memo %s: %s", self.storage_path, exc)

    def _persist(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.storage_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._memos, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.storage_path)

    def set_memo(self, tx_hash: str, memo: str) -> None:
        key = tx_hash.lower()
        self._memos[key] = memo
        self._persist()
        ev = self._events.get(key)
        if ev is not None:
            ev.set()

    def delete_memo(self, tx_hash: str) -> None:
        key = tx_hash.lower()
        self._events.pop(key, None)
        if self._memos.pop(key, None) is not None:
            self._persist()

    def get_memo(self, tx_hash: str) -> Optional[str]:
        return self._memos.get(tx_hash.lower())

    async def wait_for_memo(self, tx_hash: str, timeout: float = 10.0) -> Optional[str]:
        key = tx_hash.lower()
        existing = self._memos.get(key)
        if existing is not None:
            return existing
        ev = self._events.setdefault(key, asyncio.Event())
        try:
            await asyncio.wait_for(ev.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            pass
        return self._memos.get(key)


memo_store = MemoStore()


def build_memo_sign_message(tx_hash: str, memo: str) -> str:
    return f"IS355 AMM DEX Receipt Memo\ntxHash: {tx_hash.lower()}\nmemo: {memo}"


def recover_memo_signer(tx_hash: str, memo: str, signature: str) -> str:
    message_text = build_memo_sign_message(tx_hash, memo)
    signable = encode_defunct(text=message_text)
    return Account.recover_message(signable, signature=signature)


def default_tx_sender_lookup(tx_hash: str) -> str:
    w3 = get_web3()
    tx = w3.eth.get_transaction(tx_hash)
    if tx is None or "from" not in tx:
        raise KeyError(f"Không tìm thấy giao dịch {tx_hash}")
    return tx["from"]


tx_sender_lookup: Callable[[str], str] = default_tx_sender_lookup


@router.post("/memo")
async def submit_receipt_memo(body: MemoRequest) -> dict:
    try:
        signer = recover_memo_signer(body.txHash, body.memo, body.signature)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Chữ ký không hợp lệ: {exc}") from exc

    try:
        tx_from = tx_sender_lookup(body.txHash)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy giao dịch trên node: {exc}") from exc

    if signer.lower() != tx_from.lower():
        raise HTTPException(status_code=403, detail="Người ký không khớp với địa chỉ gửi giao dịch (from)")

    memo_store.set_memo(body.txHash, body.memo)
    logger.info("Đã lưu memo cho tx=%s từ ví %s", body.txHash, signer)
    return {"status": "ok", "txHash": body.txHash.lower(), "signer": signer}


class KeyRequest(BaseModel):
    txHash: str
    nonce: str
    expiresAt: str
    domain: str
    signature: str


@router.post("/key")
def get_receipt_key(body: KeyRequest) -> dict:
    if not auth.TX_HASH_RE.match(body.txHash) or not auth.SIGNATURE_RE.match(body.signature):
        raise HTTPException(status_code=400, detail="malformed txHash or signature")
    tx_hash = body.txHash.lower()
    signer = auth.verify_auth(body.domain, "receipt-key", tx_hash, body.nonce, body.expiresAt, body.signature)
    try:
        cid, trader = auth.receipt_lookup(tx_hash)
        if not cid:
            raise HTTPException(status_code=404, detail="no receipt")
        if signer.lower() == trader.lower():
            role = "trader"
        elif auth.auditor_lookup(signer):
            role = "auditor"
        else:
            raise HTTPException(status_code=403, detail="not trader or auditor")
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Registry read failed for %s: %s", tx_hash, exc)
        raise HTTPException(status_code=502, detail="chain unavailable") from exc
    key = derive_receipt_key(settings.server_master_key, tx_hash)
    return {"key": "0x" + key.hex(), "cid": cid, "role": role}
