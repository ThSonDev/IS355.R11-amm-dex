import asyncio
import json
import logging
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

from web3 import Web3

from backend.app.api.receipts import MemoStore, memo_store
from backend.app.config import settings
from backend.app.crypto.receipt_crypto import build_receipt_envelope, load_auditor_public_key
from backend.app.ipfs.client import IPFSClient, ipfs_client
from backend.app.tx_queue.queue import SequentialTxQueue

logger = logging.getLogger(__name__)


def is_large_trade(amount_in: int, reserve_in_before: int, large_trade_bps: int = 200) -> bool:
    if reserve_in_before <= 0 or amount_in <= 0:
        return False
    return amount_in * 10_000 >= large_trade_bps * reserve_in_before


def build_receipt_payload(
    *,
    tx_hash: str,
    block_number: int,
    timestamp: int,
    trader: str,
    token_in: str,
    token_out: str,
    amount_in: int,
    amount_out: int,
    fee_amount: int,
    reserve_in_before: int,
    reserve_out_before: int,
    memo: Optional[str],
) -> dict[str, Any]:
    reserve_in_after = reserve_in_before + amount_in
    reserve_out_after = max(0, reserve_out_before - amount_out)

    exec_price = (Decimal(amount_out) / Decimal(amount_in)) if amount_in > 0 else Decimal(0)
    spot_before = (
        (Decimal(reserve_out_before) / Decimal(reserve_in_before))
        if reserve_in_before > 0
        else Decimal(0)
    )
    if spot_before > 0 and exec_price > 0:
        impact_ratio = max(Decimal(0), (spot_before - exec_price) / spot_before)
        price_impact_bps = int((impact_ratio * Decimal(10_000)).quantize(Decimal("1")))
    else:
        price_impact_bps = 0

    return {
        "txHash": tx_hash,
        "blockNumber": int(block_number),
        "timestamp": int(timestamp),
        "trader": Web3.to_checksum_address(trader),
        "tokenIn": Web3.to_checksum_address(token_in),
        "tokenOut": Web3.to_checksum_address(token_out),
        "amountIn": str(amount_in),
        "amountOut": str(amount_out),
        "executionPrice": f"{exec_price:.18f}".rstrip("0").rstrip(".") or "0",
        "priceImpactBps": price_impact_bps,
        "feeAmount": str(fee_amount),
        "reserveInBefore": str(reserve_in_before),
        "reserveOutBefore": str(reserve_out_before),
        "reserveInAfter": str(reserve_in_after),
        "reserveOutAfter": str(reserve_out_after),
        "memo": memo or "",
    }


class BlockCursorStore:
    """Lưu con trỏ block cuối đã xử lý; tự reset về deployBlock nếu chainId hoặc genesis hash thay đổi."""

    def __init__(self, state_path: Path):
        self.state_path = state_path

    def load_or_reset(self, chain_id: int, genesis_hash: str, deploy_block: int) -> int:
        if self.state_path.exists():
            try:
                data = json.loads(self.state_path.read_text(encoding="utf-8"))
                if (
                    int(data.get("chainId", -1)) == int(chain_id)
                    and str(data.get("genesisHash", "")).lower() == genesis_hash.lower()
                    and "lastProcessedBlock" in data
                ):
                    return int(data["lastProcessedBlock"])
                logger.info(
                    "Phát hiện chainId hoặc genesisHash thay đổi (cũ=%s/%s, mới=%s/%s) -> reset con trỏ về deployBlock=%d",
                    data.get("chainId"),
                    data.get("genesisHash"),
                    chain_id,
                    genesis_hash,
                    deploy_block,
                )
            except Exception as exc:
                logger.warning("Không đọc được state con trỏ block (%s), reset về deployBlock=%d", exc, deploy_block)

        initial_cursor = max(0, int(deploy_block) - 1)
        self.save(chain_id, genesis_hash, initial_cursor)
        return initial_cursor

    def save(self, chain_id: int, genesis_hash: str, last_processed_block: int) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "chainId": int(chain_id),
            "genesisHash": genesis_hash,
            "lastProcessedBlock": int(last_processed_block),
        }
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)


class SwapEventListener:
    def __init__(
        self,
        *,
        w3: Web3,
        router_contract,
        registry_contract,
        deploy_block: int = 0,
        cursor_store: Optional[BlockCursorStore] = None,
        memos: MemoStore = memo_store,
        ipfs: IPFSClient = ipfs_client,
        tx_queue: Optional[SequentialTxQueue] = None,
        master_key: Optional[str] = None,
        auditor_public_key: Any = None,
        large_trade_bps: int = settings.large_trade_bps,
        memo_wait_seconds: float = settings.memo_wait_seconds,
        poll_interval_seconds: float = settings.poll_interval_seconds,
        log_chunk_blocks: int = settings.log_chunk_blocks,
    ):
        self.w3 = w3
        self.router = router_contract
        self.registry = registry_contract
        self.deploy_block = deploy_block
        self.cursor_store = cursor_store or BlockCursorStore(Path(settings.data_dir) / "listener_state.json")
        self.memos = memos
        self.ipfs = ipfs
        self.tx_queue = tx_queue or SequentialTxQueue()
        self.master_key = master_key if master_key is not None else settings.server_master_key
        self._auditor_pub = auditor_public_key
        self.large_trade_bps = large_trade_bps
        self.memo_wait_seconds = memo_wait_seconds
        self.poll_interval_seconds = poll_interval_seconds
        self.log_chunk_blocks = max(1, log_chunk_blocks)

        self._chain_id: Optional[int] = None
        self._genesis_hash: Optional[str] = None
        self.last_processed_block: Optional[int] = None
        self._running = False
        self._task: Optional[asyncio.Task] = None

    def _get_auditor_pub(self):
        if self._auditor_pub is None:
            self._auditor_pub = load_auditor_public_key(settings.auditor_public_key_path)
        return self._auditor_pub

    def initialize_cursor(self) -> int:
        self._chain_id = int(self.w3.eth.chain_id)
        genesis_block = self.w3.eth.get_block(0)
        raw_hash = genesis_block["hash"]
        self._genesis_hash = raw_hash.hex() if hasattr(raw_hash, "hex") else str(raw_hash)
        if not self._genesis_hash.startswith("0x"):
            self._genesis_hash = "0x" + self._genesis_hash
        self.last_processed_block = self.cursor_store.load_or_reset(
            self._chain_id, self._genesis_hash, self.deploy_block
        )
        logger.info(
            "Khởi động SwapEventListener: chainId=%d genesis=%s cursor=%d",
            self._chain_id,
            self._genesis_hash[:12],
            self.last_processed_block,
        )
        return self.last_processed_block

    def _receipt_exists_onchain(self, tx_hash_hex: str) -> bool:
        if self.registry is None:
            return False
        tx_bytes = bytes.fromhex(tx_hash_hex.removeprefix("0x"))
        rec = self.registry.functions.getReceipt(tx_bytes).call()
        cid = rec[0] if isinstance(rec, (list, tuple)) else getattr(rec, "cid", "")
        return bool(cid)

    async def process_swap_event(self, event: dict[str, Any]) -> Optional[str]:
        args = event["args"]
        raw_tx = event["transactionHash"]
        tx_hash = raw_tx.hex() if hasattr(raw_tx, "hex") else str(raw_tx)
        if not tx_hash.startswith("0x"):
            tx_hash = "0x" + tx_hash

        amount_in = int(args["amountIn"])
        reserve_in_before = int(args["reserveInBefore"])

        if not is_large_trade(amount_in, reserve_in_before, self.large_trade_bps):
            logger.debug("Bỏ qua swap nhỏ tx=%s (amountIn=%d, reserveIn=%d)", tx_hash, amount_in, reserve_in_before)
            return None

        if await asyncio.to_thread(self._receipt_exists_onchain, tx_hash):
            logger.info("Biên lai đã tồn tại trên Registry cho tx=%s -> bỏ qua (idempotent)", tx_hash)
            return None

        memo = await self.memos.wait_for_memo(tx_hash, timeout=self.memo_wait_seconds)

        block_num = int(event["blockNumber"])
        block_info = await asyncio.to_thread(self.w3.eth.get_block, block_num)
        ts = int(block_info["timestamp"])

        receipt_obj = build_receipt_payload(
            tx_hash=tx_hash,
            block_number=block_num,
            timestamp=ts,
            trader=args["trader"],
            token_in=args["tokenIn"],
            token_out=args["tokenOut"],
            amount_in=amount_in,
            amount_out=int(args["amountOut"]),
            fee_amount=int(args["feeAmount"]),
            reserve_in_before=reserve_in_before,
            reserve_out_before=int(args["reserveOutBefore"]),
            memo=memo,
        )

        envelope = build_receipt_envelope(
            receipt_payload=receipt_obj,
            server_master_key_hex=self.master_key,
            tx_hash=tx_hash,
            chain_id=self._chain_id or int(self.w3.eth.chain_id),
            timestamp=ts,
            auditor_public_key=self._get_auditor_pub(),
        )
        envelope_bytes = json.dumps(envelope, indent=2, ensure_ascii=False).encode("utf-8")
        cid = await self.ipfs.add_bytes(envelope_bytes, filename=f"receipt-{tx_hash[:10]}.json")
        logger.info("Đã upload biên lai mã hóa lên Kubo: tx=%s cid=%s", tx_hash, cid)

        # Wait for the attachReceipt result: poll_once moves the cursor only after this, and a failure here
        # leaves it behind so the next poll retries (the Registry check above makes the retry idempotent).
        await (await self.tx_queue.enqueue(tx_hash=tx_hash, trader=args["trader"], cid=cid))
        self.memos.delete_memo(tx_hash)
        await self.ipfs.pin_to_pinata(cid, name=f"receipt-{tx_hash[:10]}")
        return cid

    async def poll_once(self) -> int:
        if self.last_processed_block is None:
            self.initialize_cursor()
        assert self.last_processed_block is not None
        assert self._chain_id is not None and self._genesis_hash is not None

        latest_block = await asyncio.to_thread(lambda: self.w3.eth.block_number)
        confirmed_to = latest_block - 1
        if confirmed_to <= self.last_processed_block:
            return 0

        processed_count = 0
        from_block = self.last_processed_block + 1
        while from_block <= confirmed_to:
            # Hosted RPCs cap the eth_getLogs range (Alchemy free tier: 10 blocks), so walk the gap in chunks.
            to_block = min(from_block + self.log_chunk_blocks - 1, confirmed_to)
            events = await asyncio.to_thread(
                lambda: self.router.events.SwapExecuted().get_logs(from_block=from_block, to_block=to_block)
            )
            events_by_block: dict[int, list[dict[str, Any]]] = {}
            for ev in events:
                events_by_block.setdefault(int(ev["blockNumber"]), []).append(ev)

            for blk in range(from_block, to_block + 1):
                for ev in events_by_block.get(blk, []):
                    await self.process_swap_event(ev)
                    processed_count += 1
                self.last_processed_block = blk
                self.cursor_store.save(self._chain_id, self._genesis_hash, blk)
            from_block = to_block + 1

        return processed_count

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await self.poll_once()
            except Exception as exc:
                logger.error("Lỗi trong vòng lặp SwapEventListener: %s", exc)
            await asyncio.sleep(self.poll_interval_seconds)

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._running = True
            self._task = asyncio.create_task(self._run_loop(), name="swap-event-listener")

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
