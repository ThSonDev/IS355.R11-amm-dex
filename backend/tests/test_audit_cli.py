import json

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from backend import audit_cli
from backend.app.crypto.receipt_crypto import build_receipt_envelope

TX = "0x" + "ab" * 32
MASTER = "0x" + "99" * 32
RECEIPT = {"txHash": TX, "amountIn": "500", "memo": "Hoa don #001"}


def _keypair(tmp_path, name):
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    path = tmp_path / name
    path.write_bytes(
        priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    return priv.public_key(), path


@pytest.fixture
def setup(tmp_path):
    pub, key_path = _keypair(tmp_path, "auditor.pem")
    envelope = build_receipt_envelope(RECEIPT, MASTER, TX, 31337, 1_700_000_000, pub)
    store = {"bafkreitest": json.dumps(envelope).encode()}

    def fetch(cid):
        return store[cid]

    return key_path, store, fetch


def test_decrypt_by_cid_and_by_txhash(setup):
    key_path, _, fetch = setup
    assert audit_cli.decrypt_target("bafkreitest", str(key_path), fetch=fetch) == RECEIPT
    got = audit_cli.decrypt_target(TX, str(key_path), cid_lookup=lambda h: "bafkreitest", fetch=fetch)
    assert got == RECEIPT


def test_wrong_key_exits_1(setup, tmp_path, monkeypatch, capsys):
    _, _, fetch = setup
    _, other = _keypair(tmp_path, "other.pem")
    monkeypatch.setattr(audit_cli, "fetch_envelope", fetch)
    assert audit_cli.main(["decrypt", "bafkreitest", "--key", str(other)]) == 1
    out = capsys.readouterr()
    assert out.out == "" and out.err.startswith("error: wrong key")


def test_cid_not_found_exits_1(setup, monkeypatch, capsys):
    key_path, _, fetch = setup
    monkeypatch.setattr(audit_cli, "fetch_envelope", fetch)
    monkeypatch.setattr(audit_cli, "lookup_cid", lambda h: "")
    assert audit_cli.main(["decrypt", TX, "--key", str(key_path)]) == 1
    assert "no receipt on the Registry" in capsys.readouterr().err
    assert audit_cli.main(["decrypt", "bafkreimissing", "--key", str(key_path)]) == 1
    assert "cannot fetch" in capsys.readouterr().err


def test_main_prints_pretty_json(setup, monkeypatch, capsys):
    key_path, _, fetch = setup
    monkeypatch.setattr(audit_cli, "fetch_envelope", fetch)
    assert audit_cli.main(["decrypt", "bafkreitest", "--key", str(key_path)]) == 0
    assert json.loads(capsys.readouterr().out) == RECEIPT
