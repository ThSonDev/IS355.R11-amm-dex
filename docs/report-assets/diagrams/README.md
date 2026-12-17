# Sơ đồ cho báo cáo

Nguồn Graphviz trong `src/`. Vẽ lại tất cả:

    cd docs/report-assets/diagrams/src && for f in *.dot; do dot -Tpng:cairo -Gdpi=200 "$f" -o "../${f%.dot}.png"; done

| File | Nội dung |
|---|---|
| uc-giao-dich.png | Use case: giao dịch, thanh khoản (include/extend) |
| uc-quan-tri.png | Use case: governance, biên lai, phân quyền |
| act-swap-lon.png | Activity có swimlane: swap lớn → biên lai mã hóa → đọc |
| act-governance.png | Activity có swimlane: vòng đời đề xuất đổi phí |
| phan-bo-du-lieu.png | Lưu gì, chạy gì: người dùng / backend / blockchain / IPFS |
| rbac-vai-tro.png | RBAC: tài khoản → vai trò → quyền |
| rbac-doi-quyen.png | Đổi quyền của một ví (grant/revoke AUDITOR) |
| ma-hoa-bien-lai.png | Luồng khóa: HKDF, AES-GCM, RSA-OAEP, cấp khóa, kiểm toán ngoại tuyến |
