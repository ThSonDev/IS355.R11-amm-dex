# IS355 AMM DEX — Backend Service

## Chạy Backend (một lệnh)
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

## Chạy kiểm thử
```bash
python -m pytest backend/tests -v
```

## 1. Quản lý khóa & Bảo mật
- **Cặp khóa kiểm toán (`RSA-3072`, PKCS#8 / SPKI, `OAEP-SHA256`):**
  - `keys/auditor_public.pem`: Nạp vào backend thông qua biến môi trường `AUDITOR_PUBLIC_KEY_PATH=keys/auditor_public.pem` để bọc khóa phiên AES-256-GCM của từng biên lai.
  - `keys/auditor_private.pem`: **Giữ ngoại tuyến bên ngoài repo, tuyệt đối không đưa vào backend hay commit lên Git** (tạo tệp nguyên tử quyền `0600`, hỗ trợ mã hóa mật khẩu PKCS#8 `--passphrase`). Backend chỉ cần và chỉ sử dụng `auditor_public.pem`.
- **Khóa chủ máy chủ (`SERVER_MASTER_KEY`):** Chuỗi ngẫu nhiên 64 ký tự hex (256-bit), là đầu vào HKDF để dựng khóa phiên `K` cho từng biên lai.

## 2. Cách sinh khóa
- Chế độ Dev/CI: `python3 backend/scripts/gen_keys.py`
- Chế độ Production: `python3 backend/scripts/gen_keys.py --passphrase "<mat-khau-manh>"`
- Lưu ý: Không commit thư mục `keys/`, file `*.pem` hoặc `.env` lên Git.