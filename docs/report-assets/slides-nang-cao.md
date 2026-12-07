# Nội dung slide phần nâng cao (5 slide)

Nguồn số liệu: `research/sandwich/results.md`, `research/lvr/results.csv`, `research/lvr/results.svg`. Mọi số trích từ bài báo ghi rõ mục/phương trình và phiên bản arXiv. Phần **[Nhóm đề xuất]** là của nhóm, không có trong bài báo.

---

## Slide 1. Vì sao cần phần nâng cao

- AMM x·y=k minh bạch: ai cũng thấy giao dịch đang chờ và giá trong pool.
- Hai rủi ro được nghiên cứu nhiều:
  1. **Sandwich attack**: kẻ tấn công kẹp giao dịch của người dùng → người dùng mất tiền (Zhou et al., IEEE S&P 2021, arXiv 2009.14021v1).
  2. **LVR (loss-versus-rebalancing)**: LP mất tiền cho arbitrageur khi giá ngoài thay đổi (Milionis et al., arXiv 2208.06046v6).
- Mục tiêu: **tái lập số liệu bài báo trên code của nhóm**, rồi đưa vào sản phẩm (cảnh báo trên màn Swap) hoặc mô phỏng (phí động).

Ghi chú người nói: nhấn mạnh "tái lập đúng bài báo trước, đề xuất sau".

---

## Slide 2. Sandwich attack: mô hình và tái lập

- Kẻ tấn công: mua trước (TA1) → giao dịch nạn nhân (TV) → bán sau (TA2). Nạn nhân vẫn thành công vì còn trong mức trượt giá cho phép.
- Tái lập Fig. 5 và mục IV-A của bài báo (arXiv 2009.14021v1):

| Đại lượng | Bài báo | Nhóm |
|---|---|---|
| TA1 vào (ETH) | 18.59 | 18.59 |
| TA1 ra (SAI) | 2,754.32 | 2,754.32 |
| TA2 ra (ETH) | 18.68 | 18.68 |
| Lời ròng, chi phí 0.01 ETH | 0.08 | 0.08 |
| Giao dịch nạn nhân nhỏ nhất bị tấn công có lời (Fig. 7) | 24.26 | 24.26 |

- Chạy thật trên Anvil (pool 10000/10000, phí 0.3%): 15/15 trường hợp **mô hình = on-chain chính xác**, thứ tự TA1 > TV > TA2.

---

## Slide 3. Phòng thủ: mức trượt giá an toàn s*

- Bài báo (App. C-A-1): trượt giá càng thấp, lợi nhuận kẻ tấn công càng nhỏ. Commit-reveal **không đủ** (App. C-B-2a vẫn kẹp được) → nhóm không chọn.
- Ví dụ nạn nhân 1000 TKA, trượt giá 1%: kẻ tấn công lời 10.61 TKA, nạn nhân mất 9.07 TKB.
- s* = mức trượt giá lớn nhất mà lời kẻ tấn công ≤ chi phí G:

| Nạn nhân (TKA) | s* (G = 0.05) | s* (G = 0.5) |
|---|---|---|
| 100 | 0.0711% | 0.7123% |
| 500 | 0.0101% | 0.1018% |
| 1000 | 0.0047% | 0.0470% |

- **[Nhóm đề xuất]** Sản phẩm: API `GET /sandwich/check` + cảnh báo trên màn Swap, nút "Dùng trượt giá an toàn".
- Trượt giá 0: không bị kẹp, nhưng giao dịch dễ revert (chỉ mất gas).

Ghi chú người nói: demo trực tiếp, nhập 1000 TKA, trượt giá 1% → hiện cảnh báo → bấm nút.

---

## Slide 4. LVR: LP mất bao nhiêu và vì sao

- LVR của pool x·y=k: **LVR = σ²/8 · V** mỗi đơn vị thời gian (arXiv 2208.06046v6, eq. 19).
- Có phí γ: arbitrageur chỉ giao dịch với xác suất P_trade = 1/(1+η) (arXiv 2305.14604v2, Corollary 2).
- Mô phỏng của nhóm (1M block, Poisson 12 s) khớp bài báo trong 3 sai số chuẩn:
  - Phí 0, σ = 5%/ngày: 3.114 ± 0.007 bp/ngày so với σ²/8 = 3.125.
  - Phí 30 bp: arbitrage 0.376 so với 0.382, phí thu 2.718 so với 2.743.
- Phí cố định 30 bp **lỗ ở biến động cao**: −8.9 bp/ngày khi σ = 20%/ngày, vì LVR tăng theo σ² còn phí đứng yên.

---

## Slide 5. Phí động theo biến động [Nhóm đề xuất]

- Bài báo **không** đề xuất công thức phí. Nhóm suy ra từ Theorem 3/4 (arXiv 2305.14604v2):
  **f = clamp(η*·σ̂·√(Δt/2), 5 bp, 100 bp)**, chọn η* để f = 30 bp khi σ = 5%/ngày.
- Kết quả: giảm lợi nhuận arbitrage **60%** (σ 20%) và **44%** (σ 10%).
- Trung thực:
  - Thua ở **3/15** ô (biến động thấp khi volume không tăng; σ 10% khi volume rất nhạy với phí).
  - Độ nhạy volume (ε) không có trong bài báo, nhóm giả định.
  - σ̂ đo từ giá của chính pool bị lệch thấp → triển khai thật cần giá ngoài (oracle/keeper). Trên chain: đổi phí qua Governor + Timelock đã có.
- Hình: `research/lvr/results.svg`.

Ghi chú người nói: kết luận "phí động có ích khi biến động cao, không phải luôn thắng".
