"""Offline auditor tool: python -m backend.audit_cli decrypt <txHash|CID> --key <pem>
and python -m backend.audit_cli report --key <pem> [--from-block N] [--to-block M] [--out report.csv].

Needs only the chain RPC (txHash form), the IPFS gateway and the auditor RSA private key; the backend process is not used.
"""
import argparse
import asyncio
import base64
import csv
import json
import re
import sys
from pathlib import Path
from typing import Callable

from backend.app.chain.client import get_web3
from backend.app.chain.contracts import get_contract
from backend.app.config import settings
from backend.app.crypto.receipt_crypto import decrypt_receipt_envelope_with_key, load_auditor_private_key, unwrap_key_for_auditor
from backend.app.ipfs.client import IPFSClient

TX_HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")


class CliError(Exception):
    pass


def lookup_cid(tx_hash: str) -> str:
    return get_contract("DEXRegistry").functions.getReceipt(bytes.fromhex(tx_hash[2:])).call()[0]


def fetch_envelope(cid: str) -> bytes:
    return asyncio.run(IPFSClient().get_bytes(cid))


def decrypt_target(
    target: str,
    key_path: str,
    passphrase: str | None = None,
    *,
    cid_lookup: Callable[[str], str] | None = None,
    fetch: Callable[[str], bytes] | None = None,
) -> dict:
    cid = target
    if TX_HASH_RE.match(target):
        try:
            cid = (cid_lookup or lookup_cid)(target)
        except Exception as exc:
            raise CliError(f"cannot read the Registry: {exc}") from exc
        if not cid:
            raise CliError(f"no receipt on the Registry for {target}")
    return _decrypt_cid(cid, _load_key(key_path, passphrase), fetch)


def _load_key(key_path: str, passphrase: str | None):
    try:
        return load_auditor_private_key(key_path, passphrase)
    except Exception as exc:
        raise CliError(f"cannot load private key {key_path}: {exc}") from exc


def _decrypt_cid(cid: str, private_key, fetch: Callable[[str], bytes] | None) -> dict:
    try:
        envelope = json.loads((fetch or fetch_envelope)(cid))
    except Exception as exc:
        raise CliError(f"cannot fetch a valid envelope for CID {cid}: {exc}") from exc
    try:
        k = unwrap_key_for_auditor(base64.b64decode(envelope["wrapAuditor"]), private_key)
    except Exception as exc:
        raise CliError("wrong key: wrapAuditor cannot be opened with this private key") from exc
    try:
        return decrypt_receipt_envelope_with_key(envelope, k)
    except Exception as exc:
        raise CliError(f"envelope is malformed or corrupted: {type(exc).__name__}") from exc


def registry_log_source() -> Callable[[int, int], list[dict]]:
    """ReceiptAttached logs of [from_block, to_block] as {block, txHash, trader, cid}."""
    events = get_contract("DEXRegistry").events.ReceiptAttached()

    def source(from_block: int, to_block: int) -> list[dict]:
        return [
            {"block": e["blockNumber"], "txHash": "0x" + bytes(e["args"]["txHash"]).hex(), "trader": e["args"]["trader"], "cid": e["args"]["cid"]}
            for e in events.get_logs(from_block=from_block, to_block=to_block)
        ]

    return source


def default_from_block() -> int:
    try:
        return int(json.loads(Path(settings.deployments_path).read_text(encoding="utf-8")).get("deployBlock", 0))
    except OSError:
        return 0


def build_report(
    key_path: str,
    passphrase: str | None,
    from_block: int,
    to_block: int,
    *,
    log_source: Callable[[int, int], list[dict]],
    fetch: Callable[[str], bytes] | None = None,
    chunk: int | None = None,
) -> list[dict]:
    """One row per receipt in the block range; a receipt that cannot be fetched or decrypted gets an `error` cell."""
    private_key = _load_key(key_path, passphrase)
    step = max(1, chunk or settings.log_chunk_blocks)  # hosted RPCs cap the eth_getLogs range
    rows = []
    for start in range(from_block, to_block + 1, step):
        try:
            logs = log_source(start, min(start + step - 1, to_block))
        except Exception as exc:
            raise CliError(f"cannot read Registry logs for blocks {start}..: {exc}") from exc
        for log in logs:
            row = {"block": log["block"], "txHash": log["txHash"], "trader": log["trader"]}
            try:
                payload = _decrypt_cid(log["cid"], private_key, fetch)
                row.update({k: v for k, v in payload.items() if k not in ("txHash", "trader", "blockNumber")})
            except CliError as exc:
                row["error"] = str(exc)
            rows.append(row)
    return rows


def write_csv(rows: list[dict], out) -> None:
    columns = ["block", "txHash", "trader"]
    for row in rows:
        columns += [k for k in row if k not in columns and k != "error"]
    writer = csv.DictWriter(out, fieldnames=columns + ["error"], restval="")
    writer.writeheader()
    for row in rows:
        # memo is user-typed: stop spreadsheet apps from running a cell that starts with = + - @ as a formula
        writer.writerow({k: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v for k, v in row.items()})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="audit_cli", description="Decrypt a DEX receipt as the auditor")
    sub = parser.add_subparsers(dest="command", required=True)
    dec = sub.add_parser("decrypt", help="decrypt a receipt by txHash or CID")
    dec.add_argument("target", help="0x + 64 hex txHash, or an IPFS CID")
    dec.add_argument("--key", required=True, help="auditor RSA private key (PKCS#8 PEM)")
    dec.add_argument("--passphrase", help="passphrase if the PEM is encrypted")
    rep = sub.add_parser("report", help="CSV of every receipt in a block range")
    rep.add_argument("--key", required=True, help="auditor RSA private key (PKCS#8 PEM)")
    rep.add_argument("--passphrase", help="passphrase if the PEM is encrypted")
    rep.add_argument("--from-block", type=int, help="default: deployBlock of the deployments file, else 0")
    rep.add_argument("--to-block", type=int, help="default: latest block")
    rep.add_argument("--out", help="CSV file (default: stdout)")
    args = parser.parse_args(argv)
    try:
        if args.command == "report":
            return _report(args)
        receipt = decrypt_target(args.target, args.key, args.passphrase)
    except CliError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0


def _report(args) -> int:
    try:
        to_block = args.to_block if args.to_block is not None else get_web3().eth.block_number
        from_block = args.from_block if args.from_block is not None else default_from_block()
        rows = build_report(args.key, args.passphrase, from_block, to_block, log_source=registry_log_source())
    except CliError:
        raise
    except Exception as exc:
        raise CliError(f"cannot read the chain: {exc}") from exc
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            write_csv(rows, f)
    else:
        write_csv(rows, sys.stdout)
    failed = sum("error" in r for r in rows)
    print(f"{len(rows)} receipts, {failed} failed", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
