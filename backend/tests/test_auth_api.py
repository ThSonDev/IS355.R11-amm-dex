import hashlib

import pytest
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi.testclient import TestClient

from backend.app.api import auth, proposals
from backend.app.api.auth import build_auth_message
from backend.app.config import settings
from backend.app.crypto.receipt_crypto import derive_receipt_key
from backend.app.main import app

DOMAIN = "localhost:5173"
TX = "0x" + "ab" * 32
MASTER = "0x" + "99" * 32
CID = "bafkreifake0001"
PDF = b"%PDF-1.7\r\n\xff\x00binary\r\n--boundary-like\r\n%%EOF"

trader = Account.create()
auditor = Account.create()
stranger = Account.create()


class FakeIPFS:
    def __init__(self):
        self.stored: list[bytes] = []

    async def add_bytes(self, data, filename="file.bin"):
        self.stored.append(data)
        return "bafkreiproposal"

    async def pin_to_pinata(self, cid, name=None, jwt=None):
        return False


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "enable_listener", False)
    monkeypatch.setattr(settings, "server_master_key", MASTER)
    monkeypatch.setattr(settings, "chain_id", 31337)
    monkeypatch.setattr(settings, "auth_domains", "localhost:5173,127.0.0.1:5173")
    monkeypatch.setattr(auth, "_nonces", {})
    monkeypatch.setattr(auth, "receipt_lookup", lambda h: (CID, trader.address) if h == TX else ("", "0x" + "00" * 20))
    monkeypatch.setattr(auth, "auditor_lookup", lambda a: a == auditor.address)
    monkeypatch.setattr(auth, "votes_lookup", lambda a: (100, 100) if a == trader.address else (99, 100))
    monkeypatch.setattr(proposals, "ipfs_client", FakeIPFS())
    return TestClient(app)


def sign(acct, purpose, subject, nonce, expires_at, domain=DOMAIN, chain_id=31337):
    msg = build_auth_message(domain, purpose, chain_id, subject, nonce, expires_at)
    return "0x" + acct.sign_message(encode_defunct(text=msg)).signature.hex()


def key_body(client, acct, tx=TX, **kw):
    n = client.get("/auth/nonce").json()
    domain = kw.pop("domain", DOMAIN)
    sig = sign(acct, "receipt-key", tx, n["nonce"], n["expiresAt"], domain=domain, **kw)
    return {"txHash": tx, "nonce": n["nonce"], "expiresAt": n["expiresAt"], "domain": domain, "signature": sig}


def test_golden_vector():
    assert build_auth_message(
        "localhost:5173", "receipt-key", 31337, "0x" + "00" * 31 + "ab", "0123456789abcdef0123456789abcdef", "2026-12-07T10:05:00Z"
    ) == (
        "IS355 AMM DEX Authorization\ndomain: localhost:5173\npurpose: receipt-key\nchainId: 31337\n"
        "subject: 0x00000000000000000000000000000000000000000000000000000000000000ab\n"
        "nonce: 0123456789abcdef0123456789abcdef\nexpiresAt: 2026-12-07T10:05:00Z"
    )


def test_nonce_format(client):
    n = client.get("/auth/nonce").json()
    assert len(n["nonce"]) == 32 and n["expiresAt"].endswith("Z") and len(n["expiresAt"]) == 20


def test_trader_gets_key(client):
    r = client.post("/receipts/key", json=key_body(client, trader))
    assert r.status_code == 200
    assert r.json() == {"key": "0x" + derive_receipt_key(MASTER, TX).hex(), "cid": CID, "role": "trader"}


def test_auditor_gets_key(client):
    r = client.post("/receipts/key", json=key_body(client, auditor))
    assert r.status_code == 200 and r.json()["role"] == "auditor"


def test_stranger_403_then_nonce_burned(client):
    body = key_body(client, stranger)
    r = client.post("/receipts/key", json=body)
    assert r.status_code == 403 and r.json() == {"detail": "not trader or auditor"}
    r = client.post("/receipts/key", json=body)
    assert r.status_code == 401 and r.json() == {"detail": "nonce used"}


def test_expired_nonce(client, monkeypatch):
    body = key_body(client, trader)
    real = auth.now
    monkeypatch.setattr(auth, "now", lambda: real() + 301)
    r = client.post("/receipts/key", json=body)
    assert r.status_code == 401 and r.json() == {"detail": "nonce expired"}


def test_bad_domain_and_unknown_nonce_and_tampered_expiry(client):
    r = client.post("/receipts/key", json=key_body(client, trader, domain="evil.example"))
    assert r.status_code == 401 and r.json() == {"detail": "bad domain"}
    body = key_body(client, trader)
    r = client.post("/receipts/key", json={**body, "nonce": "0" * 32})
    assert r.json() == {"detail": "unknown nonce"}
    body = key_body(client, trader)
    r = client.post("/receipts/key", json={**body, "expiresAt": "2099-01-01T00:00:00Z"})
    assert r.status_code == 401 and r.json() == {"detail": "nonce expired"}


def test_no_receipt_404(client):
    other = "0x" + "cd" * 32
    r = client.post("/receipts/key", json=key_body(client, trader, tx=other))
    assert r.status_code == 404 and r.json() == {"detail": "no receipt"}


def test_signature_for_another_chain_fails(client):
    r = client.post("/receipts/key", json=key_body(client, trader, chain_id=1))
    assert r.status_code == 403  # recovers to a different address, not the trader


def test_chain_id_comes_from_settings(client, monkeypatch):
    monkeypatch.setattr(settings, "chain_id", 11155111)
    assert client.post("/receipts/key", json=key_body(client, trader, chain_id=31337)).status_code != 200
    assert client.post("/receipts/key", json=key_body(client, trader, chain_id=11155111)).status_code == 200


def test_malformed_400_and_garbage_signature_401(client):
    body = key_body(client, trader)
    assert client.post("/receipts/key", json={**body, "txHash": "0x12"}).status_code == 400
    assert client.post("/receipts/key", json={**body, "signature": "0x12"}).status_code == 400
    r = client.post("/receipts/key", json={**body, "signature": "0x" + "00" * 65})
    assert r.status_code == 401 and r.json() == {"detail": "bad signature"}


def upload(client, acct, pdf=PDF, signed_pdf=None):
    n = client.get("/auth/nonce").json()
    subject = "sha256:" + hashlib.sha256(signed_pdf if signed_pdf is not None else pdf).hexdigest()
    sig = sign(acct, "proposal-upload", subject, n["nonce"], n["expiresAt"])
    return client.post(
        "/proposals/upload",
        data={"nonce": n["nonce"], "expiresAt": n["expiresAt"], "domain": DOMAIN, "signature": sig},
        files={"file": ("proposal.pdf", pdf, "application/pdf")},
    )


def test_upload_ok(client):
    r = upload(client, trader)
    assert r.status_code == 200 and r.json() == {"cid": "bafkreiproposal"}
    assert proposals.ipfs_client.stored == [PDF]  # bytes survive the multipart round trip


def test_upload_rejections(client):
    r = upload(client, trader, pdf=b"MZ not a pdf")
    assert r.status_code == 415 and r.json() == {"detail": "pdf only"}
    assert upload(client, trader, pdf=b"%PDF-" + b"0" * (5 * 1024 * 1024)).status_code == 413
    r = upload(client, stranger)
    assert r.status_code == 403 and r.json() == {"detail": "not enough votes"}
    assert upload(client, trader, signed_pdf=b"%PDF-other").status_code == 403  # signed another file: signer is not the trader
