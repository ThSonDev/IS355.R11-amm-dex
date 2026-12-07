"""Offline auditor tool: python -m backend.audit_cli decrypt <txHash|CID> --key <pem>.

Needs only the chain RPC (txHash form), the IPFS gateway and the auditor RSA private key; the backend process is not used.
"""
import argparse
import asyncio
import base64
import json
import re
import sys
from typing import Callable

from backend.app.chain.contracts import get_contract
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
    try:
        private_key = load_auditor_private_key(key_path, passphrase)
    except Exception as exc:
        raise CliError(f"cannot load private key {key_path}: {exc}") from exc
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="audit_cli", description="Decrypt a DEX receipt as the auditor")
    sub = parser.add_subparsers(dest="command", required=True)
    dec = sub.add_parser("decrypt", help="decrypt a receipt by txHash or CID")
    dec.add_argument("target", help="0x + 64 hex txHash, or an IPFS CID")
    dec.add_argument("--key", required=True, help="auditor RSA private key (PKCS#8 PEM)")
    dec.add_argument("--passphrase", help="passphrase if the PEM is encrypted")
    args = parser.parse_args(argv)
    try:
        receipt = decrypt_target(args.target, args.key, args.passphrase)
    except CliError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
