# Interop Python (`cryptography`) <-> Browser (`Web Crypto API`)

Tài liệu đối chiếu tham số mật mã dùng chung giữa Backend (**BE-10**) và Frontend (**FE-23**).

| Thành phần | Python (`cryptography`) | Web Crypto (`crypto.subtle`) | Ghi chú |
|---|---|---|---|
| **Khóa `K`** | 32 bytes (Base64) | `importKey("raw", kBytes, {name: "AES-GCM"}, false, ["decrypt"])` | `HKDF-SHA256(master, salt=txHash, info="receipt-v1")` |
| **Thuật toán** | `AESGCM(key)` | `{name: "AES-GCM", iv, tagLength: 128}` | Tên chuẩn `"AES-GCM"` |
| **Độ dài IV** | 12 bytes (`os.urandom(12)`) | `Uint8Array(12)` từ `envelope.iv` | 96-bit nonce |
| **Auth Tag** | 16 bytes nối cuối `ciphertext` | Truyền nguyên buffer `ciphertext` | Web Crypto tự tách 16 byte cuối |
| **RSA Key** | `PrivateFormat.PKCS8` | `importKey("pkcs8", der, {name: "RSA-OAEP", hash: "SHA-256"}, false, ["decrypt"])` | Chỉ nhận PKCS#8 (`BEGIN PRIVATE KEY`) |
| **OAEP Hash** | `SHA256` + `MGF1(SHA256)` | `{name: "RSA-OAEP"}` (hash: `SHA-256`) | Hash chính và MGF1 đều là SHA-256 |

## Cách chạy kiểm thử
- Tự động qua pytest: `python -m pytest backend/tests/test_interop.py -v`
- Thủ công trên trình duyệt: chạy `python -m backend.tests.interop.generate_sample`, mở `backend/tests/interop/index.html` và dán dữ liệu từ `sample_bundle.json`.
