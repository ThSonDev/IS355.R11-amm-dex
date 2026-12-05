import base64
import secrets

import pytest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from backend.app.crypto import (
    build_receipt_envelope,
    decrypt_receipt_envelope_as_auditor,
    decrypt_receipt_envelope_with_key,
    derive_receipt_key,
    encrypt_aes_gcm,
    unwrap_key_for_auditor,
    wrap_key_for_auditor,
)


@pytest.fixture(scope="module")
def auditor_rsa_keypair():
    priv = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    pub = priv.public_key()
    return priv, pub


def test_hkdf_deterministic_and_txhash_isolation():
    master_key = secrets.token_hex(32)
    tx_hash_1 = "0x" + "11" * 32
    tx_hash_2 = "0x" + "22" * 32

    k1_a = derive_receipt_key(master_key, tx_hash_1)
    k1_b = derive_receipt_key(master_key, tx_hash_1.removeprefix("0x"))
    k2 = derive_receipt_key(master_key, tx_hash_2)

    assert len(k1_a) == 32
    assert k1_a == k1_b
    assert k1_a != k2


def test_hkdf_known_answer():
    k = derive_receipt_key(bytes(range(32)).hex(), "0x" + "ab" * 32)
    assert k.hex() == "03d31d9c2b87d3c3ca5292c174700f2c4964bd20874b6bc810ff14042d9ed566"


def test_same_key_encryptions_use_different_iv():
    key = secrets.token_bytes(32)
    iv1, ct1 = encrypt_aes_gcm(b"same plaintext", key)
    iv2, ct2 = encrypt_aes_gcm(b"same plaintext", key)
    assert iv1 != iv2
    assert ct1 != ct2


def test_rsa_oaep_wrap_and_unwrap_key(auditor_rsa_keypair):
    priv_key, pub_key = auditor_rsa_keypair
    k = secrets.token_bytes(32)

    wrapped = wrap_key_for_auditor(k, pub_key)
    unwrapped = unwrap_key_for_auditor(wrapped, priv_key)
    assert unwrapped == k

    # Kiểm tra đọc từ PEM PKCS#8 có passphrase & SPKI Public Key
    priv_pem = priv_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(b"audit-pass-2026"),
    )
    pub_pem = pub_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    wrapped_from_pem = wrap_key_for_auditor(k, pub_pem)
    unwrapped_from_pem = unwrap_key_for_auditor(
        wrapped_from_pem, priv_pem, passphrase="audit-pass-2026"
    )
    assert unwrapped_from_pem == k


def test_envelope_encrypt_decrypt_roundtrip_and_schema(auditor_rsa_keypair):
    priv_key, pub_key = auditor_rsa_keypair
    master_key = secrets.token_hex(32)
    tx_hash = "0x" + "ab" * 32
    receipt = {
        "txHash": tx_hash,
        "block": 1024,
        "timestamp": 1732800000,
        "trader": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "tokenIn": "TKA",
        "tokenOut": "TKB",
        "amountIn": "500000000000000000000",
        "amountOut": "474829100000000000000",
        "memo": "Hoa don doi soat #HD-2026-089 - Cong ty ABC",
    }

    envelope = build_receipt_envelope(
        receipt_payload=receipt,
        server_master_key_hex=master_key,
        tx_hash=tx_hash,
        chain_id=31337,
        timestamp=1732800000,
        auditor_public_key=pub_key,
    )

    # Kiểm tra schema JSON chuẩn mục 5.1 ARCHITECTURE.md
    assert envelope["v"] == 1
    assert envelope["alg"] == "AES-256-GCM"
    assert len(base64.b64decode(envelope["iv"])) == 12
    assert envelope["meta"] == {
        "txHash": tx_hash,
        "chainId": 31337,
        "timestamp": 1732800000,
    }

    # 1. Giải mã bằng K (luồng Trader / Backend cấp khóa)
    k = derive_receipt_key(master_key, tx_hash)
    assert decrypt_receipt_envelope_with_key(envelope, k) == receipt

    # 2. Giải mã bằng RSA Private Key (luồng Auditor CLI ngoại tuyến)
    assert decrypt_receipt_envelope_as_auditor(envelope, priv_key) == receipt


def test_tampered_ciphertext_raises_invalid_tag(auditor_rsa_keypair):
    _, pub_key = auditor_rsa_keypair
    master_key = secrets.token_hex(32)
    tx_hash = "0x" + "cd" * 32
    receipt = {"txHash": tx_hash, "memo": "Noi dung bi mat"}

    envelope = build_receipt_envelope(
        receipt_payload=receipt,
        server_master_key_hex=master_key,
        tx_hash=tx_hash,
        chain_id=31337,
        timestamp=1732800000,
        auditor_public_key=pub_key,
    )

    # Sửa 1 byte bất kỳ của ciphertext
    raw_ct = bytearray(base64.b64decode(envelope["ciphertext"]))
    raw_ct[0] ^= 0xFF
    tampered_envelope = {
        **envelope,
        "ciphertext": base64.b64encode(bytes(raw_ct)).decode("ascii"),
    }

    k = derive_receipt_key(master_key, tx_hash)
    with pytest.raises(InvalidTag):
        decrypt_receipt_envelope_with_key(tampered_envelope, k)
