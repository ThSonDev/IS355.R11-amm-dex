import csv
import io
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


# --- report ---

def _log(block, n, cid):
    return {"block": block, "txHash": "0x" + f"{n:02x}" * 32, "trader": "0xTrader", "cid": cid}


def test_report_rows_error_row_and_chunk_boundaries(setup):
    key_path, store, fetch = setup
    ranges = []
    logs = {5: [_log(5, 1, "bafkreitest")], 14: [_log(14, 2, "bafkreimissing")]}

    def source(a, b):
        ranges.append((a, b))
        return [log for blk, ls in logs.items() if a <= blk <= b for log in ls]

    rows = audit_cli.build_report(str(key_path), None, 3, 23, log_source=source, fetch=fetch, chunk=10)
    assert ranges == [(3, 12), (13, 22), (23, 23)]
    assert [r["block"] for r in rows] == [5, 14]
    ok, bad = rows
    assert ok["amountIn"] == "500" and ok["memo"] == "Hoa don #001" and "error" not in ok
    assert "blockNumber" not in ok and ok["txHash"] == "0x" + "01" * 32
    assert bad["error"].startswith("cannot fetch") and "amountIn" not in bad


def test_report_csv_columns_and_summary(setup, monkeypatch, tmp_path, capsys):
    key_path, _, fetch = setup
    monkeypatch.setattr(audit_cli, "fetch_envelope", fetch)
    monkeypatch.setattr(audit_cli, "registry_log_source", lambda: lambda a, b: [_log(5, 1, "bafkreitest"), _log(6, 2, "nope")])
    out = tmp_path / "r.csv"
    assert audit_cli.main(["report", "--key", str(key_path), "--from-block", "0", "--to-block", "9", "--out", str(out)]) == 0
    lines = list(csv.DictReader(out.open(newline="")))
    assert list(lines[0])[:3] == ["block", "txHash", "trader"] and list(lines[0])[-1] == "error"
    assert lines[0]["memo"] == "Hoa don #001" and lines[0]["error"] == ""
    assert lines[1]["error"] and lines[1]["memo"] == ""
    assert capsys.readouterr().err.strip() == "2 receipts, 1 failed"


def test_report_wrong_key_and_formula_memo(setup, tmp_path):
    key_path, _, fetch = setup
    _, other = _keypair(tmp_path, "other.pem")
    rows = audit_cli.build_report(str(other), None, 0, 9, log_source=lambda a, b: [_log(5, 1, "bafkreitest")], fetch=fetch)
    assert rows[0]["error"].startswith("wrong key")
    buf = io.StringIO()
    audit_cli.write_csv([{"block": 1, "txHash": "0x1", "trader": "0x2", "memo": "=HYPERLINK(1)"}], buf)
    assert "'=HYPERLINK(1)" in buf.getvalue()
