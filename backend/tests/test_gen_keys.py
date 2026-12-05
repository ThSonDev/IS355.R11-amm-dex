import os
import stat
from pathlib import Path
import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from backend.scripts.gen_keys import generate_auditor_keypair, generate_server_master_key


def test_generate_auditor_keypair_and_oaep(tmp_path: Path):
    priv_path, pub_path = generate_auditor_keypair(keys_dir=tmp_path)
    assert stat.S_IMODE(os.stat(priv_path).st_mode) == 0o600

    priv_key = serialization.load_pem_private_key(priv_path.read_bytes(), password=None)
    pub_key = serialization.load_pem_public_key(pub_path.read_bytes())
    assert isinstance(priv_key, rsa.RSAPrivateKey) and priv_key.key_size == 3072

    aes_key = os.urandom(32)
    ct = pub_key.encrypt(
        aes_key,
        padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )
    pt = priv_key.decrypt(
        ct,
        padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
    )
    assert pt == aes_key


def test_encrypted_private_key_with_passphrase(tmp_path: Path):
    priv_path, _ = generate_auditor_keypair(keys_dir=tmp_path, passphrase="Secret-2026!")
    with pytest.raises(TypeError):
        serialization.load_pem_private_key(priv_path.read_bytes(), password=None)
    priv_key = serialization.load_pem_private_key(priv_path.read_bytes(), password=b"Secret-2026!")
    assert priv_key.key_size == 3072


def test_server_master_key_format():
    mk = generate_server_master_key()
    assert len(mk) == 64
    int(mk, 16)
