import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from web3 import Web3

REPO_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = REPO_ROOT / "backend" / "assets"
SCHEMA_PATH = ASSETS_DIR / "tokenlist.schema.json"

TOKEN_SPECS = [
    {"contract": "TokenA", "symbol": "TKA", "name": "Token A", "decimals": 18, "logo": "tka.svg"},
    {"contract": "TokenB", "symbol": "TKB", "name": "Token B", "decimals": 18, "logo": "tkb.svg"},
    {"contract": "DEXToken", "symbol": "DEX", "name": "IS355 DEX Governance Token", "decimals": 18, "logo": "dex.svg"},
]

REGISTRY_MINIMAL_ABI = [
    {
        "inputs": [{"internalType": "string", "name": "cid", "type": "string"}],
        "name": "setTokenList",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [],
        "name": "tokenListCID",
        "outputs": [{"internalType": "string", "name": "", "type": "string"}],
        "stateMutability": "view",
        "type": "function",
    },
]


def upload_bytes_to_kubo(data: bytes, filename: str, kubo_api_url: str = "http://127.0.0.1:5001") -> str:
    url = f"{kubo_api_url.rstrip('/')}/api/v0/add"
    params = {"cid-version": 1, "pin": "true"}
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(url, params=params, files={"file": (filename, data)})
        resp.raise_for_status()
        payload = resp.json()
    cid = payload.get("Hash")
    if not cid:
        raise RuntimeError(f"Kubo không trả về Hash CID cho {filename}: {payload}")
    return cid


def validate_token_list(token_list: dict[str, Any], schema_path: Path = SCHEMA_PATH) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        import jsonschema
        jsonschema.validate(instance=token_list, schema=schema)
    except ImportError:
        for req in schema["required"]:
            if req not in token_list:
                raise ValueError(f"Thiếu trường bắt buộc: {req}")
        if not isinstance(token_list["tokens"], list) or len(token_list["tokens"]) == 0:
            raise ValueError("Danh sách tokens không được rỗng")
        for tok in token_list["tokens"]:
            for req in ("chainId", "address", "name", "symbol", "decimals"):
                if req not in tok:
                    raise ValueError(f"Token thiếu trường {req}: {tok}")
            if not re.match(r"^0x[a-fA-F0-9]{40}$", tok["address"]):
                raise ValueError(f"Địa chỉ token không hợp lệ: {tok['address']}")
            if "logoURI" in tok and not re.match(r"^(ipfs|https?)://.+", tok["logoURI"]):
                raise ValueError(f"logoURI không hợp lệ: {tok['logoURI']}")


def build_token_list(
    deployment: dict[str, Any],
    logo_cids: dict[str, str],
    version: tuple[int, int, int] = (1, 0, 0),
    timestamp_iso: str | None = None,
) -> dict[str, Any]:
    chain_id = int(deployment["chainId"])
    contracts = deployment["contracts"]
    tokens = []
    for spec in TOKEN_SPECS:
        contract_info = contracts.get(spec["contract"])
        if not contract_info or not contract_info.get("address"):
            raise KeyError(f"Không tìm thấy địa chỉ {spec['contract']} trong file deployment")
        logo_cid = logo_cids[spec["symbol"]]
        tokens.append({
            "chainId": chain_id,
            "address": Web3.to_checksum_address(contract_info["address"]),
            "name": spec["name"],
            "symbol": spec["symbol"],
            "decimals": spec["decimals"],
            "logoURI": f"ipfs://{logo_cid}",
        })

    ts = timestamp_iso or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    token_list = {
        "name": "IS355 AMM DEX Token List",
        "timestamp": ts,
        "version": {"major": version[0], "minor": version[1], "patch": version[2]},
        "keywords": ["is355", "amm", "dex", "defi"],
        "logoURI": f"ipfs://{logo_cids['DEX']}",
        "tokens": tokens,
    }
    validate_token_list(token_list)
    return token_list


def set_token_list_onchain(
    cid: str,
    deployment: dict[str, Any],
    rpc_url: str,
    admin_private_key: str,
) -> str | None:
    reg_info = deployment.get("contracts", {}).get("DEXRegistry")
    if not reg_info or not reg_info.get("address"):
        return None
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        raise ConnectionError(f"Không kết nối được RPC tại {rpc_url}")
    account = w3.eth.account.from_key(admin_private_key)
    abi = reg_info.get("abi") or REGISTRY_MINIMAL_ABI
    registry = w3.eth.contract(address=Web3.to_checksum_address(reg_info["address"]), abi=abi)
    tx = registry.functions.setTokenList(cid).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "chainId": int(deployment["chainId"]),
    })
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    if receipt.status != 1:
        raise RuntimeError(f"Giao dịch setTokenList thất bại: {tx_hash.hex()}")
    return tx_hash.hex()


def resolve_deployment_path(explicit_path: str | None) -> Path:
    if explicit_path:
        return Path(explicit_path)
    anvil_path = REPO_ROOT / "deployments" / "anvil.json"
    if anvil_path.exists():
        return anvil_path
    return REPO_ROOT / "deployments" / "example.json"


def publish_tokenlist(
    deployment_path: Path,
    kubo_api_url: str = "http://127.0.0.1:5001",
    gateway_url: str = "http://localhost:8080",
    rpc_url: str | None = None,
    admin_private_key: str | None = None,
    skip_onchain: bool = False,
) -> dict[str, Any]:
    deployment = json.loads(deployment_path.read_text(encoding="utf-8"))
    logo_cids: dict[str, str] = {}
    for spec in TOKEN_SPECS:
        svg_bytes = (ASSETS_DIR / spec["logo"]).read_bytes()
        logo_cids[spec["symbol"]] = upload_bytes_to_kubo(svg_bytes, spec["logo"], kubo_api_url)

    token_list = build_token_list(deployment, logo_cids)
    json_bytes = json.dumps(token_list, indent=2, ensure_ascii=False).encode("utf-8")
    tokenlist_cid = upload_bytes_to_kubo(json_bytes, "tokenlist.json", kubo_api_url)

    tx_hash = None
    if not skip_onchain and rpc_url and admin_private_key:
        tx_hash = set_token_list_onchain(tokenlist_cid, deployment, rpc_url, admin_private_key)

    return {
        "logo_cids": logo_cids,
        "tokenlist_cid": tokenlist_cid,
        "gateway_url": f"{gateway_url.rstrip('/')}/ipfs/{tokenlist_cid}",
        "tx_hash": tx_hash,
        "token_list": token_list,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload logo + Token List lên IPFS và gọi Registry.setTokenList")
    parser.add_argument("--deployment", default=None, help="Đường dẫn file deployments/*.json (mặc định anvil.json)")
    parser.add_argument("--kubo-api", default=os.getenv("IPFS_API_URL", "http://127.0.0.1:5001"))
    parser.add_argument("--gateway", default=os.getenv("IPFS_GATEWAY_URL", "http://localhost:8080"))
    parser.add_argument("--rpc-url", default=os.getenv("RPC_URL", "http://127.0.0.1:8545"))
    parser.add_argument("--admin-key", default=os.getenv("ADMIN_PRIVATE_KEY", ""))
    parser.add_argument("--skip-onchain", action="store_true", help="Chỉ upload IPFS & in CID, bỏ qua bước gọi Registry")
    args = parser.parse_args()

    dep_path = resolve_deployment_path(args.deployment)
    res = publish_tokenlist(
        deployment_path=dep_path,
        kubo_api_url=args.kubo_api,
        gateway_url=args.gateway,
        rpc_url=args.rpc_url,
        admin_private_key=args.admin_key or None,
        skip_onchain=args.skip_onchain,
    )
    print("=== Logo CIDs ===")
    for sym, cid in res["logo_cids"].items():
        print(f"  {sym}: ipfs://{cid} -> {args.gateway.rstrip('/')}/ipfs/{cid}")
    print("\n=== Token List CID ===")
    print(f"  {res['tokenlist_cid']}")
    print(f"  Gateway URL: {res['gateway_url']}")
    if res["tx_hash"]:
        print(f"  Registry.setTokenList txHash: {res['tx_hash']}")
    else:
        print("  [INFO] Chưa gọi DEXRegistry.setTokenList (thiếu ADMIN_PRIVATE_KEY / DEXRegistry hoặc dùng --skip-onchain).")


if __name__ == "__main__":
    main()
