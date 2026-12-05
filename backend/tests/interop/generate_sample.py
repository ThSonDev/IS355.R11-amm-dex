import base64, json, secrets
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from backend.app.crypto import build_receipt_envelope, derive_receipt_key

OUT_DIR = Path(__file__).resolve().parent

def create_interop_fixtures(out_dir: Path = OUT_DIR) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    priv_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    priv_pkcs8_pem = priv_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")
    master_key_hex = secrets.token_hex(32)
    tx_hash = "0x" + "ab" * 32
    receipt = {
        "txHash": tx_hash, "block": 2048, "timestamp": 1732805000,
        "trader": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "tokenIn": "TKA", "tokenOut": "TKB",
        "amountIn": "500000000000000000000", "amountOut": "474829100000000000000",
        "memo": "Hoa don doi soat #HD-2026-099",
    }
    envelope = build_receipt_envelope(receipt, master_key_hex, tx_hash, 31337, 1732805000, priv_key.public_key())
    k_b64 = base64.b64encode(derive_receipt_key(master_key_hex, tx_hash)).decode("ascii")
    bundle = {"envelope": envelope, "k_base64": k_b64, "auditor_private_pkcs8_pem": priv_pkcs8_pem, "expected_receipt": receipt}
    (out_dir / "sample_bundle.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    return bundle

if __name__ == "__main__":
    b = create_interop_fixtures()
    print("=== K (base64) ===\n" + b["k_base64"])
    print("\n=== JSON Envelope ===\n" + json.dumps(b["envelope"], indent=2))
