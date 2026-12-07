import asyncio
import json
import time
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi.testclient import TestClient

from backend.app.api import receipts as receipts_api
from backend.app.api.receipts import MemoStore, build_memo_sign_message
from backend.app.config import settings
from backend.app.crypto.receipt_crypto import (
    decrypt_receipt_envelope_as_auditor,
    decrypt_receipt_envelope_with_key,
    derive_receipt_key,
)
from backend.app.listener.swap_listener import (
    BlockCursorStore,
    SwapEventListener,
    is_large_trade,
)
from backend.app.main import app
from backend.app.tx_queue.queue import SequentialTxQueue


def _gen_auditor_rsa_pair():
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = priv.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    pub_pem = priv.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return priv_pem, pub_pem


class FakeIPFS:
    def __init__(self):
        self.stored: dict[str, bytes] = {}
        self.pinned: list[str] = []

    async def add_bytes(self, data: bytes, filename: str = "file.bin") -> str:
        cid = f"bafkreifake{len(self.stored) + 1:04d}"
        self.stored[cid] = data
        return cid

    async def pin_to_pinata(self, cid: str, name: str | None = None, jwt: str | None = None) -> bool:
        self.pinned.append(cid)
        return False


class FakeRegistry:
    def __init__(self):
        self.receipts: dict[str, tuple[str, str, int]] = {}

    class _Functions:
        def __init__(self, parent: "FakeRegistry"):
            self.parent = parent

        def getReceipt(self, tx_bytes: bytes):
            tx_hex = "0x" + tx_bytes.hex()
            rec = self.parent.receipts.get(tx_hex, ("", "0x0000000000000000000000000000000000000000", 0))
            return SimpleNamespace(call=lambda: rec)

    @property
    def functions(self):
        return self._Functions(self)


class FakeRouter:
    def __init__(self, events_by_block: dict[int, list[dict]]):
        self.events_by_block = events_by_block

    class _Events:
        def __init__(self, parent: "FakeRouter"):
            self.parent = parent

        def SwapExecuted(self):
            parent = self.parent

            class _EventFilter:
                def get_logs(self, from_block: int, to_block: int):
                    out = []
                    for b in range(from_block, to_block + 1):
                        out.extend(parent.events_by_block.get(b, []))
                    return out

            return _EventFilter()

    @property
    def events(self):
        return self._Events(self)


class FakeEth:
    def __init__(self, chain_id: int = 31337, block_number: int = 10, genesis_hash: str = "0x" + "11" * 32):
        self.chain_id = chain_id
        self.block_number = block_number
        self.genesis_hash = genesis_hash

    def get_block(self, block_id: int):
        if block_id == 0:
            return {"hash": bytes.fromhex(self.genesis_hash.removeprefix("0x")), "timestamp": 1_700_000_000}
        return {"hash": bytes.fromhex("22" * 32), "timestamp": 1_700_000_000 + block_id * 12}


class FakeWeb3:
    def __init__(self, eth: FakeEth):
        self.eth = eth


def _make_swap_event(tx_hash: str, block_number: int, trader: str, amount_in_tokens: int, reserve_in_tokens: int = 10_000):
    return {
        "transactionHash": bytes.fromhex(tx_hash.removeprefix("0x")),
        "blockNumber": block_number,
        "args": {
            "trader": trader,
            "tokenIn": "0x1111111111111111111111111111111111111111",
            "tokenOut": "0x2222222222222222222222222222222222222222",
            "amountIn": amount_in_tokens * 10**18,
            "amountOut": int(amount_in_tokens * 0.95 * 10**18),
            "feeAmount": int(amount_in_tokens * 0.003 * 10**18),
            "reserveInBefore": reserve_in_tokens * 10**18,
            "reserveOutBefore": 10_000 * 10**18,
            "to": trader,
        },
    }


def test_large_trade_threshold_50_vs_500():
    reserve = 10_000 * 10**18
    assert is_large_trade(50 * 10**18, reserve, large_trade_bps=200) is False
    assert is_large_trade(199 * 10**18, reserve, large_trade_bps=200) is False
    assert is_large_trade(200 * 10**18, reserve, large_trade_bps=200) is True
    assert is_large_trade(500 * 10**18, reserve, large_trade_bps=200) is True


def test_block_cursor_resets_on_chain_or_genesis_change(tmp_path):
    store = BlockCursorStore(tmp_path / "state.json")
    assert store.load_or_reset(31337, "0x" + "aa" * 32, deploy_block=5) == 4
    store.save(31337, "0x" + "aa" * 32, 25)
    assert store.load_or_reset(31337, "0x" + "aa" * 32, deploy_block=5) == 25

    assert store.load_or_reset(31337, "0x" + "bb" * 32, deploy_block=5) == 4


def test_post_receipts_memo_endpoint_and_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "enable_listener", False)
    store = MemoStore(tmp_path / "memos.json")
    monkeypatch.setattr(receipts_api, "memo_store", store)

    trader_acct = Account.create()
    other_acct = Account.create()
    tx_hash = "0x" + "ab" * 32
    monkeypatch.setattr(receipts_api, "tx_sender_lookup", lambda h: trader_acct.address)

    client = TestClient(app)

    bad_msg = encode_defunct(text=build_memo_sign_message(tx_hash, "Hoa don #001"))
    bad_sig = other_acct.sign_message(bad_msg).signature.hex()
    resp_403 = client.post("/receipts/memo", json={"txHash": tx_hash, "memo": "Hoa don #001", "signature": bad_sig})
    assert resp_403.status_code == 403

    good_msg = encode_defunct(text=build_memo_sign_message(tx_hash, "Hoa don #001"))
    good_sig = trader_acct.sign_message(good_msg).signature.hex()
    resp_200 = client.post("/receipts/memo", json={"txHash": tx_hash, "memo": "Hoa don #001", "signature": good_sig})
    assert resp_200.status_code == 200

    reloaded = MemoStore(tmp_path / "memos.json")
    assert reloaded.get_memo(tx_hash) == "Hoa don #001"


@pytest.mark.asyncio
async def test_listener_end_to_end_500_vs_50_idempotent_and_sequential_queue(tmp_path):
    trader = Account.create().address
    priv_pem, pub_pem = _gen_auditor_rsa_pair()
    master_key = "0x" + "99" * 32

    tx_small = "0x" + "01" * 32
    tx_large_1 = "0x" + "02" * 32
    tx_large_2 = "0x" + "03" * 32

    events_by_block = {
        2: [_make_swap_event(tx_small, block_number=2, trader=trader, amount_in_tokens=50)],
        3: [
            _make_swap_event(tx_large_1, block_number=3, trader=trader, amount_in_tokens=500),
            _make_swap_event(tx_large_2, block_number=3, trader=trader, amount_in_tokens=600),
        ],
    }

    fake_eth = FakeEth(chain_id=31337, block_number=4)
    fake_w3 = FakeWeb3(fake_eth)
    fake_router = FakeRouter(events_by_block)
    fake_registry = FakeRegistry()
    fake_ipfs = FakeIPFS()
    memos = MemoStore(tmp_path / "memos.json")
    memos.set_memo(tx_large_1, "Doi soat lo hang A")

    call_log: list[tuple[str, str]] = []
    attempts: dict[str, int] = {}

    def sequential_sender(tx_h: str, trd: str, cid: str) -> str:
        attempts[tx_h] = attempts.get(tx_h, 0) + 1
        if tx_h == tx_large_1 and attempts[tx_h] == 1:
            raise RuntimeError("Transient RPC timeout")
        time.sleep(0.02)
        call_log.append((tx_h, cid))
        fake_registry.receipts[tx_h] = (cid, trd, 1_700_000_050)
        return "0x" + "ff" * 32

    tx_q = SequentialTxQueue(send_fn=sequential_sender, max_retries=3, retry_delay=0.01)
    tx_q.start()

    listener = SwapEventListener(
        w3=fake_w3,
        router_contract=fake_router,
        registry_contract=fake_registry,
        deploy_block=1,
        cursor_store=BlockCursorStore(tmp_path / "cursor.json"),
        memos=memos,
        ipfs=fake_ipfs,
        tx_queue=tx_q,
        master_key=master_key,
        auditor_public_key=pub_pem,
        memo_wait_seconds=0.05,
    )

    try:
        processed = await listener.poll_once()
        assert processed == 3
        await asyncio.wait_for(tx_q._queue.join(), timeout=2.0)

        assert [c[0] for c in call_log] == [tx_large_1, tx_large_2]
        assert tx_small not in fake_registry.receipts

        cid_1 = fake_registry.receipts[tx_large_1][0]
        env_1 = json.loads(fake_ipfs.stored[cid_1].decode("utf-8"))
        k_1 = derive_receipt_key(master_key, tx_large_1)
        dec_trader = decrypt_receipt_envelope_with_key(env_1, k_1)
        dec_auditor = decrypt_receipt_envelope_as_auditor(env_1, priv_pem)
        assert dec_trader == dec_auditor
        assert dec_trader["memo"] == "Doi soat lo hang A"
        assert dec_trader["amountIn"] == str(500 * 10**18)
        assert memos.get_memo(tx_large_1) is None  # deleted once the receipt exists
        assert "Doi soat" not in (tmp_path / "memos.json").read_text(encoding="utf-8")

        listener_restarted = SwapEventListener(
            w3=fake_w3,
            router_contract=fake_router,
            registry_contract=fake_registry,
            deploy_block=1,
            cursor_store=BlockCursorStore(tmp_path / "cursor_new.json"),
            memos=memos,
            ipfs=fake_ipfs,
            tx_queue=tx_q,
            master_key=master_key,
            auditor_public_key=pub_pem,
            memo_wait_seconds=0.05,
        )
        await listener_restarted.poll_once()
        await asyncio.wait_for(tx_q._queue.join(), timeout=2.0)
        assert len(call_log) == 2
    finally:
        await tx_q.stop()


@pytest.mark.asyncio
async def test_cursor_and_memo_kept_when_attach_receipt_fails(tmp_path):
    trader = Account.create().address
    _, pub_pem = _gen_auditor_rsa_pair()
    tx_large = "0x" + "02" * 32
    events_by_block = {3: [_make_swap_event(tx_large, block_number=3, trader=trader, amount_in_tokens=500)]}
    memos = MemoStore(tmp_path / "memos.json")
    memos.set_memo(tx_large, "keep me")

    def always_fails(tx_h: str, trd: str, cid: str) -> str:
        raise RuntimeError("RPC down")

    tx_q = SequentialTxQueue(send_fn=always_fails, max_retries=1, retry_delay=0.01)
    tx_q.start()
    listener = SwapEventListener(
        w3=FakeWeb3(FakeEth(chain_id=31337, block_number=4)),
        router_contract=FakeRouter(events_by_block),
        registry_contract=FakeRegistry(),
        deploy_block=1,
        cursor_store=BlockCursorStore(tmp_path / "cursor.json"),
        memos=memos,
        ipfs=FakeIPFS(),
        tx_queue=tx_q,
        master_key="0x" + "99" * 32,
        auditor_public_key=pub_pem,
        memo_wait_seconds=0.05,
    )
    try:
        with pytest.raises(RuntimeError):
            await listener.poll_once()
        assert listener.last_processed_block == 2  # block 3 not marked done
        assert json.loads((tmp_path / "cursor.json").read_text(encoding="utf-8"))["lastProcessedBlock"] == 2
        assert memos.get_memo(tx_large) == "keep me"
    finally:
        await tx_q.stop()


class ChunkLimitedRouter(FakeRouter):
    """Raises like a hosted RPC when a get_logs range is wider than the cap; records every range asked."""

    def __init__(self, events_by_block, cap: int, fail_from: int | None = None):
        super().__init__(events_by_block)
        self.cap, self.fail_from, self.ranges = cap, fail_from, []
        outer = self
        inner = super().events

        class _Events:
            def SwapExecuted(self):
                real = inner.SwapExecuted()

                class _F:
                    def get_logs(self, from_block, to_block):
                        if to_block - from_block + 1 > outer.cap:
                            raise ValueError("block range too large")
                        if outer.fail_from is not None and from_block >= outer.fail_from:
                            raise ConnectionError("rpc down")
                        outer.ranges.append((from_block, to_block))
                        return real.get_logs(from_block, to_block)

                return _F()

        self._chunk_events = _Events()

    @property
    def events(self):
        return self._chunk_events


def _chunk_listener(tmp_path, router, head):
    return SwapEventListener(
        w3=FakeWeb3(FakeEth(chain_id=31337, block_number=head)),
        router_contract=router,
        registry_contract=FakeRegistry(),
        deploy_block=1,
        cursor_store=BlockCursorStore(tmp_path / "cursor.json"),
        memos=MemoStore(tmp_path / "memos.json"),
        ipfs=FakeIPFS(),
        tx_queue=SequentialTxQueue(),
        master_key="0x" + "99" * 32,
        auditor_public_key=_gen_auditor_rsa_pair()[1],
        log_chunk_blocks=10,
    )


@pytest.mark.asyncio
async def test_poll_walks_a_long_gap_in_chunks(tmp_path):
    router = ChunkLimitedRouter({}, cap=10)
    listener = _chunk_listener(tmp_path, router, head=36)  # blocks 1..35 to scan
    await listener.poll_once()
    assert router.ranges == [(1, 10), (11, 20), (21, 30), (31, 35)]
    assert listener.last_processed_block == 35
    assert json.loads((tmp_path / "cursor.json").read_text(encoding="utf-8"))["lastProcessedBlock"] == 35


@pytest.mark.asyncio
async def test_cursor_stays_at_last_completed_chunk_when_a_chunk_fails(tmp_path):
    router = ChunkLimitedRouter({}, cap=10, fail_from=21)
    listener = _chunk_listener(tmp_path, router, head=36)
    with pytest.raises(ConnectionError):
        await listener.poll_once()
    assert router.ranges == [(1, 10), (11, 20)]
    assert listener.last_processed_block == 20
    assert json.loads((tmp_path / "cursor.json").read_text(encoding="utf-8"))["lastProcessedBlock"] == 20
