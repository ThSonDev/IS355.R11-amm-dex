import asyncio
import logging
from dataclasses import dataclass
from typing import Callable, Optional
from eth_account import Account
from web3 import Web3

logger = logging.getLogger(__name__)


@dataclass
class AttachReceiptJob:
    tx_hash: str
    trader: str
    cid: str
    future: Optional[asyncio.Future] = None


class SequentialTxQueue:
    """Hàng đợi giao dịch tuần tự: 1 worker duy nhất gửi lần lượt, chờ receipt rồi mới gửi tiếp."""

    def __init__(
        self,
        send_fn: Optional[Callable[[str, str, str], str]] = None,
        max_retries: int = 3,
        retry_delay: float = 0.5,
    ):
        self._queue: asyncio.Queue[AttachReceiptJob] = asyncio.Queue()
        self._send_fn = send_fn
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._worker_task: Optional[asyncio.Task] = None
        self._running = False

    def configure_web3_sender(self, w3: Web3, registry_contract, issuer_private_key: str, chain_id: int) -> None:
        account = Account.from_key(issuer_private_key)

        def _send(tx_hash_hex: str, trader: str, cid: str) -> str:
            tx_bytes = bytes.fromhex(tx_hash_hex.removeprefix("0x"))
            checksum_trader = Web3.to_checksum_address(trader)
            nonce = w3.eth.get_transaction_count(account.address, "pending")
            tx = registry_contract.functions.attachReceipt(tx_bytes, checksum_trader, cid).build_transaction({
                "from": account.address,
                "nonce": nonce,
                "chainId": chain_id,
            })
            signed = account.sign_transaction(tx)
            sent_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = w3.eth.wait_for_transaction_receipt(sent_hash, timeout=30)
            if receipt.status != 1:
                raise RuntimeError(f"attachReceipt reverted on-chain: {sent_hash.hex()}")
            return sent_hash.hex()

        self._send_fn = _send

    def start(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._running = True
            self._worker_task = asyncio.create_task(self._worker_loop(), name="tx-queue-worker")

    async def stop(self) -> None:
        self._running = False
        if self._worker_task and not self._worker_task.done():
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

    async def enqueue(self, tx_hash: str, trader: str, cid: str) -> asyncio.Future:
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        job = AttachReceiptJob(tx_hash=tx_hash, trader=trader, cid=cid, future=fut)
        await self._queue.put(job)
        logger.info("Đã xếp hàng attachReceipt cho tx=%s trader=%s cid=%s", tx_hash, trader, cid)
        return fut

    async def _worker_loop(self) -> None:
        while self._running:
            job = await self._queue.get()
            try:
                result = await self._execute_with_retry(job)
                if job.future and not job.future.done():
                    job.future.set_result(result)
            except Exception as exc:
                logger.error("attachReceipt thất bại sau %d lần thử cho tx=%s: %s", self.max_retries, job.tx_hash, exc)
                if job.future and not job.future.done():
                    job.future.set_exception(exc)
            finally:
                self._queue.task_done()

    async def _execute_with_retry(self, job: AttachReceiptJob) -> str:
        if self._send_fn is None:
            raise RuntimeError("SequentialTxQueue chưa được cấu hình hàm gửi giao dịch")
        last_exc: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                sent_hash = await asyncio.to_thread(self._send_fn, job.tx_hash, job.trader, job.cid)
                logger.info("Đã xác nhận attachReceipt tx=%s -> onchainTx=%s (lần %d)", job.tx_hash, sent_hash, attempt)
                return sent_hash
            except Exception as exc:
                last_exc = exc
                logger.warning("Lỗi gửi attachReceipt cho tx=%s (lần %d/%d): %s", job.tx_hash, attempt, self.max_retries, exc)
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay)
        assert last_exc is not None
        raise last_exc
