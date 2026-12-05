import json
from pathlib import Path
import pytest

from backend.scripts.publish_tokenlist import (
    ASSETS_DIR,
    REPO_ROOT,
    build_token_list,
    publish_tokenlist,
    validate_token_list,
)


def test_assets_and_schema_exist():
    for fname in ("tka.svg", "tkb.svg", "dex.svg", "tokenlist.schema.json"):
        p = ASSETS_DIR / fname
        assert p.exists() and p.stat().st_size > 0


def test_build_and_validate_uniswap_tokenlist():
    dep = json.loads((REPO_ROOT / "deployments" / "example.json").read_text(encoding="utf-8"))
    logo_cids = {
        "TKA": "bafkreihdwdcefgh4dqkjv67uzcmw7ojee6xedzdetojuzjevtenxquvyku",
        "TKB": "bafkreif2pall7dybz7vecqka3zo24irdwabwdi4wc55jznaq75q7eaavvu",
        "DEX": "bafkreigaknpexyvxt76zgkitavbwx6ejgfheup5oybpm77f3pxzrvwpfdi",
    }
    tl = build_token_list(dep, logo_cids, timestamp_iso="2026-11-29T12:00:00Z")
    validate_token_list(tl)

    assert tl["name"] == "IS355 AMM DEX Token List"
    assert len(tl["tokens"]) == 3
    symbols = [t["symbol"] for t in tl["tokens"]]
    assert symbols == ["TKA", "TKB", "DEX"]
    for tok in tl["tokens"]:
        assert tok["logoURI"].startswith("ipfs://bafkrei")
        assert tok["chainId"] == dep["chainId"]


def test_validate_tokenlist_rejects_invalid_address():
    bad = {
        "name": "Bad List",
        "timestamp": "2026-11-29T12:00:00Z",
        "version": {"major": 1, "minor": 0, "patch": 0},
        "tokens": [{"chainId": 31337, "address": "0x123", "name": "Bad", "symbol": "BAD", "decimals": 18}],
    }
    with pytest.raises(Exception):
        validate_token_list(bad)


def test_publish_tokenlist_end_to_end_mocked_ipfs(monkeypatch):
    uploaded = {}

    def fake_upload(data: bytes, filename: str, kubo_api_url: str = "http://127.0.0.1:5001") -> str:
        cid = f"bafkreimock{filename.replace(".", "")}"
        uploaded[cid] = data
        return cid

    monkeypatch.setattr("backend.scripts.publish_tokenlist.upload_bytes_to_kubo", fake_upload)
    dep_path = REPO_ROOT / "deployments" / "example.json"
    res = publish_tokenlist(deployment_path=dep_path, skip_onchain=True)

    assert res["tokenlist_cid"] == "bafkreimocktokenlistjson"
    assert res["gateway_url"] == "http://localhost:8080/ipfs/bafkreimocktokenlistjson"
    published_json = json.loads(uploaded[res["tokenlist_cid"]].decode("utf-8"))
    for tok in published_json["tokens"]:
        logo_cid = tok["logoURI"].removeprefix("ipfs://")
        assert logo_cid in uploaded
        assert b"<svg" in uploaded[logo_cid]
