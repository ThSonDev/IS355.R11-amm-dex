import base64
import json
import os
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

HKDF_INFO = b"receipt-v1"
AES_KEY_LEN = 32
GCM_IV_LEN = 12


def _parse_hex_32(hex_str: str, field_name: str) -> bytes:
    cleaned = hex_str.strip()
    if cleaned.startswith(("0x", "0X")):
        cleaned = cleaned[2:]
    try:
        raw = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise ValueError(f"{field_name} không đúng định dạng hex") from exc
    if len(raw) != 32:
        raise ValueError(f"{field_name} phải dài đúng 32 byte (64 ký tự hex), nhận {len(raw)} byte")
    return raw


def derive_receipt_key(server_master_key_hex: str, tx_hash: str) -> bytes:
    """Dựng khóa phiên 32-byte K bằng HKDF-SHA256(master_key, salt=txHash, info='receipt-v1')."""
    ikm = _parse_hex_32(server_master_key_hex, "SERVER_MASTER_KEY")
    salt = _parse_hex_32(tx_hash, "txHash")
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=AES_KEY_LEN,
        salt=salt,
        info=HKDF_INFO,
    )
    return hkdf.derive(ikm)


def encrypt_aes_gcm(plaintext: bytes, key: bytes, iv: bytes | None = None) -> tuple[bytes, bytes]:
    """Mã hóa AES-256-GCM (IV 12 byte; tag 16 byte nối cuối ciphertext — chuẩn Web Crypto)."""
    if len(key) != AES_KEY_LEN:
        raise ValueError("Khóa AES-256 phải dài 32 byte")
    nonce = iv if iv is not None else os.urandom(GCM_IV_LEN)
    if len(nonce) != GCM_IV_LEN:
        raise ValueError("IV của AES-GCM phải dài 12 byte")
    ciphertext_with_tag = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce, ciphertext_with_tag


def decrypt_aes_gcm(ciphertext_with_tag: bytes, key: bytes, iv: bytes) -> bytes:
    """Giải mã AES-256-GCM và xác thực tag 16 byte ở cuối."""
    if len(key) != AES_KEY_LEN:
        raise ValueError("Khóa AES-256 phải dài 32 byte")
    if len(iv) != GCM_IV_LEN:
        raise ValueError("IV của AES-GCM phải dài 12 byte")
    return AESGCM(key).decrypt(iv, ciphertext_with_tag, None)


def load_auditor_public_key(source: str | Path | bytes) -> rsa.RSAPublicKey:
    pem_bytes = source if isinstance(source, bytes) else Path(source).read_bytes()
    pub_key = serialization.load_pem_public_key(pem_bytes)
    if not isinstance(pub_key, rsa.RSAPublicKey):
        raise TypeError("Khóa công khai Auditor phải là RSA")
    return pub_key


def load_auditor_private_key(
    source: str | Path | bytes, passphrase: str | bytes | None = None
) -> rsa.RSAPrivateKey:
    pem_bytes = source if isinstance(source, bytes) else Path(source).read_bytes()
    pwd = passphrase.encode("utf-8") if isinstance(passphrase, str) else passphrase
    priv_key = serialization.load_pem_private_key(pem_bytes, password=pwd)
    if not isinstance(priv_key, rsa.RSAPrivateKey):
        raise TypeError("Khóa bí mật Auditor phải là RSA")
    return priv_key


def wrap_key_for_auditor(key: bytes, auditor_public_key: rsa.RSAPublicKey | str | Path | bytes) -> bytes:
    """Bọc khóa K bằng RSA-OAEP (SHA-256 + MGF1-SHA256)."""
    pub_key = (
        auditor_public_key
        if isinstance(auditor_public_key, rsa.RSAPublicKey)
        else load_auditor_public_key(auditor_public_key)
    )
    return pub_key.encrypt(
        key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )


def unwrap_key_for_auditor(
    wrapped_key: bytes,
    auditor_private_key: rsa.RSAPrivateKey | str | Path | bytes,
    passphrase: str | bytes | None = None,
) -> bytes:
    """Mở wrapAuditor bằng RSA Private Key (PKCS#8) của Auditor."""
    priv_key = (
        auditor_private_key
        if isinstance(auditor_private_key, rsa.RSAPrivateKey)
        else load_auditor_private_key(auditor_private_key, passphrase=passphrase)
    )
    return priv_key.decrypt(
        wrapped_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )


def build_receipt_envelope(
    receipt_payload: dict[str, Any] | bytes | str,
    server_master_key_hex: str,
    tx_hash: str,
    chain_id: int,
    timestamp: int,
    auditor_public_key: rsa.RSAPublicKey | str | Path | bytes,
    iv: bytes | None = None,
) -> dict[str, Any]:
    """Đóng gói biên lai thành JSON Envelope theo chuẩn ARCHITECTURE mục 5.1."""
    if isinstance(receipt_payload, dict):
        plaintext = json.dumps(receipt_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    elif isinstance(receipt_payload, str):
        plaintext = receipt_payload.encode("utf-8")
    else:
        plaintext = receipt_payload

    k = derive_receipt_key(server_master_key_hex, tx_hash)
    nonce, ciphertext_with_tag = encrypt_aes_gcm(plaintext, k, iv=iv)
    wrapped = wrap_key_for_auditor(k, auditor_public_key)

    return {
        "v": 1,
        "alg": "AES-256-GCM",
        "iv": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext_with_tag).decode("ascii"),
        "wrapAuditor": base64.b64encode(wrapped).decode("ascii"),
        "meta": {
            "txHash": tx_hash,
            "chainId": chain_id,
            "timestamp": timestamp,
        },
    }


def decrypt_receipt_envelope_with_key(envelope: dict[str, Any], key: bytes) -> dict[str, Any]:
    """Giải mã envelope bằng khóa phiên K (trả về dict JSON biên lai gốc)."""
    if envelope.get("v") != 1 or envelope.get("alg") != "AES-256-GCM":
        raise ValueError("Định dạng hoặc thuật toán envelope không được hỗ trợ")
    iv = base64.b64decode(envelope["iv"])
    ciphertext_with_tag = base64.b64decode(envelope["ciphertext"])
    plaintext = decrypt_aes_gcm(ciphertext_with_tag, key, iv)
    return json.loads(plaintext.decode("utf-8"))


def decrypt_receipt_envelope_as_auditor(
    envelope: dict[str, Any],
    auditor_private_key: rsa.RSAPrivateKey | str | Path | bytes,
    passphrase: str | bytes | None = None,
) -> dict[str, Any]:
    """Luồng Auditor ngoại tuyến: mở wrapAuditor bằng RSA Private Key rồi giải mã envelope."""
    wrapped = base64.b64decode(envelope["wrapAuditor"])
    k = unwrap_key_for_auditor(wrapped, auditor_private_key, passphrase=passphrase)
    return decrypt_receipt_envelope_with_key(envelope, k)
