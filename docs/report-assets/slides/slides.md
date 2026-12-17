# Slide báo cáo cuối kỳ: DEX dựa trên AMM

File này là **nguồn duy nhất** của bộ slide. Script `build.sh` chỉ đọc file này, nên sửa nội dung ở đây rồi dựng lại, không sửa tay trong PowerPoint.

- 29 slide: 27 slide nói và 2 slide phụ lục, đạt yêu cầu dưới 30 slide.
- Thời lượng mục tiêu là 19:45, trong đó video demo dài 3:30. Nếu cần rút ngắn, bỏ các slide có ghi `cắt được`.
- Trên slide chỉ để những gì người xem cần thấy. Tên API, tên lỗi, tham số kỹ thuật và chữ "rubric yêu cầu" không đưa lên slide; người nói giải thích khi được hỏi.
- Số liệu lấy từ repo, tag `v1.0.1-demo`:
  - `forge test`: 141 test pass. `pytest`: 49 test pass. Cả hai chạy lại ngày 08/12.
  - Coverage `src` đạt 97,9% số dòng, theo CI.
  - Địa chỉ và giao dịch Sepolia lấy từ `docs/report-assets/sepolia-links.md`.
  - Phần nâng cao lấy từ `docs/report-assets/slides-nang-cao.md`.

---

## A. Hệ thống thiết kế

Mỗi quy tắc đều kèm lý do. Script dựng slide phải theo đúng các quy tắc này.

### A1. Khung slide

- Tỉ lệ 16:9, kích thước 13,333 × 7,5 in.
- Lề 0,6 in. Lưới 12 cột, khoảng cách giữa các cột 0,25 in.
  - **Lý do:** mọi khối đều bám cùng một lưới nên mắt dễ dò từ slide này sang slide kia.
- **Dải tiêu đề:** chữ tiêu đề màu navy trên nền trắng, có một vạch accent dày 6 pt ở bên trái.
  - Tiêu đề ngắn, nói thẳng nội dung slide, giọng tự nhiên như người trình bày nói ra. Tối đa 2 dòng. Không dùng câu kiểu khẩu hiệu, không dấu hai chấm giật tít, không phóng đại ("hoàn toàn", "tuyệt đối", "mọi").
  - **Lý do:** hội đồng chấm sản phẩm kỹ thuật. Lời lẽ bình thường, số liệu cụ thể thuyết phục hơn câu khẳng định mạnh.
- **Chân slide** có 3 vùng, chữ 20 pt:
  - Trái: chip tên người nói. Mỗi người có một màu viền riêng, ghi ở mục A2.
  - Giữa: tag tiêu chí rubric, ví dụ `TC1 · Hợp đồng thông minh`.
  - Phải: số slide.
  - **Lý do:** chân slide không để trống. Hội đồng luôn biết ai đang nói và slide này chứng minh tiêu chí nào.
- **Không** dùng slide chuyển chương riêng, vì sẽ tốn slide và thời gian. Khi đổi người nói thì chip ở chân slide đổi màu.
- **Không** dùng hiệu ứng chuyển cảnh, đổ bóng, gradient hay ảnh trang trí.
  - **Lý do:** mọi vùng trên slide phải mang thông tin.

### A2. Màu

Màu lấy đúng token của DApp (`frontend/src/tokens.css`). **Lý do:** slide và video demo cùng một bảng màu, nên khán giả thấy đây là một sản phẩm thống nhất.

Tỉ lệ 60/30/10 giống giao diện web:

| Vai trò | Mã | Dùng cho | Tương phản (WCAG) |
|---|---|---|---|
| Nền 60% | `#FFFFFF`, ô phụ `#F4F6F9` | Nền slide, ô nhóm nội dung | |
| Chữ chính | `#0F1B2D` | Thân bài | 17,3:1 trên trắng |
| Chữ phụ | `#475569` | Chú thích, caption | 7,6:1 trên trắng |
| Navy 30% | `#0B1F3A` | Tiêu đề, khối sơ đồ, slide bìa | Chữ trắng trên navy 16,5:1 |
| Accent 10% | `#1A5FD6` | **Chỉ** số liệu chính, mũi tên luồng, vạch tiêu đề | 5,8:1 trên trắng |
| Đạt | `#12703A` | Dấu "đạt" trong bảng rubric | 6,2:1 |
| Rủi ro | `#A82020` | Mất tiền, bị tấn công, lỗi | 7,3:1 |

- Mọi cặp màu đều đạt từ 4,5:1 trở lên (chuẩn WCAG AA). Như vậy thỏa tiêu chí "background và foreground có độ tương phản" của TC5.
- Accent là màu hiếm. Một slide có tối đa **một** điểm nhấn accent, để mắt đi thẳng tới con số quan trọng nhất.
- Màu riêng của từng người nói chỉ dùng ở viền chip chân slide: Sơn `#1A5FD6`, Minh `#12703A`, Nhàn `#7A4B00`, Quyền `#14407A`.

### A3. Chữ

- **Font: Inter.** Font này có đủ dấu tiếng Việt và đã cài trên máy Ubuntu. Chữ số trong Inter có độ rộng đều, nên các cột số trong bảng thẳng hàng.
  - Địa chỉ ví, CID và tx hash dùng **JetBrains Mono** hoặc font mono có sẵn, để phân biệt "dữ liệu máy" với "lời giải thích".
- Thang cỡ chữ (pt). Rubric yêu cầu chữ trên slide **lớn hơn 18**, nên cỡ nhỏ nhất ở mọi nơi là **20**, kể cả caption và chân slide.

| Vai trò | Cỡ | Đậm |
|---|---|---|
| Tên đề tài (bìa) | 48 | Bold |
| Tiêu đề slide | 34 | SemiBold |
| Số liệu lớn (KPI) | 60 | Bold, accent |
| Thân bài | 24 | Regular |
| Bảng, nhãn sơ đồ | 20–22 | Regular |
| Caption, chân slide | 20 | Regular, chữ phụ |

- Mỗi slide có tối đa **5 dòng ý**, mỗi dòng không quá khoảng 12 chữ. Phần còn lại đưa vào lời nói.
- Viết số theo kiểu Việt Nam: `97,9%`, `10.000 TKA`, `0,3%`. Đơn vị `bp` nghĩa là 0,01%. Lần đầu dùng thì ghi kèm, ví dụ "30 bp (0,3%)".

### A4. Hình và bảng

- Mọi hình và bảng đều có caption **"Hình n. …" / "Bảng n. …"** đặt ở dưới, cỡ 20 pt (yêu cầu của TC5).
- Ảnh chụp màn hình:
  - Cắt sát vùng có ý nghĩa, viền 1 pt màu `#C9D3E0`, không đổ bóng.
  - Chỗ cần chú ý đánh dấu bằng **một** khung accent kèm số ①②③. Số này khớp với dòng chữ bên cạnh.
- Sơ đồ vẽ bằng shape gốc của PowerPoint, không chèn ảnh. Nhờ vậy sơ đồ sắc nét và sửa được.

### A5. Bố cục

`layout` ở mỗi slide chọn một trong các kiểu sau:

| Mã | Mô tả |
|---|---|
| `cover` | Hai logo ở góc trên trái, tên đề tài, khối thành viên bên phải |
| `agenda` | Dòng thời gian ngang: phần, người nói, thời lượng, tiêu chí |
| `two-col` | So sánh 2 cột (6/6) |
| `kpi` | 3–5 ô số liệu lớn, mỗi ô có một dòng giải thích |
| `diagram` | Sơ đồ khối và mũi tên chiếm toàn bộ thân slide |
| `table` | Bảng chiếm toàn thân slide, có thể kèm 1 dòng kết luận |
| `shot-right` | Chữ 5 cột bên trái, ảnh 7 cột bên phải |
| `shot-pair` | Hai ảnh cạnh nhau (trước và sau), mỗi ảnh 1 caption |
| `video` | Một câu dẫn lớn, kèm danh sách cảnh |
| `steps` | 3 khối nối bằng mũi tên từ trái sang phải. Mỗi khối có tiêu đề đậm và 1 dòng giải thích (cú pháp `n. **Tiêu đề** \| giải thích`). Bullet bên dưới là kết luận; caption là Hình |
| `appendix` | Bảng chữ nhỏ (20 pt), không trình bày |

### A6. Cách đọc file này (cho script)

- Mỗi slide bắt đầu bằng `## Snn · Tiêu đề`.
- Dòng kế tiếp là `<!-- meta: layout=… | speaker=… | tc=… | time=… -->`.
- Thân slide là bullet, bảng hoặc ảnh `![Hình n. caption](đường dẫn)`.
- `> Lời nói:` là ghi chú người nói, đưa vào speaker notes, không hiện trên slide.

---

## B. Phân vai và thời gian

| Phần | Slide | Người nói | Thời lượng | Tiêu chí |
|---|---|---|---|---|
| Mở đầu, bài toán, kiến trúc, luồng hệ thống, lõi AMM | S01–S09 | Sơn | 5:00 | TC1 |
| Token, DeFi, quản trị, phân quyền | S10–S13 | Minh | 2:40 | TC4, TC3 |
| DApp và video demo | S14–S16 | Nhàn | 1:20 + 3:30 video | TC2 |
| IPFS, biên lai, mã hóa | S17–S19 | Quyền | 2:10 | TC3, TC2 |
| Nâng cao, đối chiếu rubric, kết luận | S20–S27 | Sơn | 5:05 | Nâng cao, TC5 |
| Phụ lục (không nói) | S28–S29 | | | TC5 |
| **Tổng** | | | **19:45** | |

- Người nói đổi theo thứ tự Sơn → Minh → Nhàn → Quyền → Sơn.
- Thứ tự đi theo dòng chảy của hệ thống: hợp đồng lõi → token → giao diện → dữ liệu ngoài chuỗi → nghiên cứu nâng cao.
- Phần nâng cao: mỗi bài báo 3 slide, theo thứ tự **vấn đề → bài báo nói gì, cơ chế ra sao → nhóm làm được gì**.
- Nếu phải rút ngắn: bỏ S26 (đối chiếu rubric), nói nhanh S06.

---

## S01 · Xây dựng sàn giao dịch phi tập trung (DEX) dựa trên AMM
<!-- meta: layout=cover | speaker=Sơn | tc=- | time=15s -->

- Logo: `assets/uit.png`, `assets/khoa-httt.png`.
- Dòng trên: Trường Đại học Công nghệ Thông tin, ĐHQG-HCM · Khoa Hệ thống Thông tin.
- Tên đề tài: **Sàn giao dịch phi tập trung (DEX) dựa trên AMM**.
- Phụ đề: Mô hình x·y = k kiểu Uniswap V2, triển khai và kiểm chứng trên Ethereum Sepolia.
- Môn học: Công nghệ Blockchain, mã lớp IS355.R11. Giảng viên: ThS. Hà Lê Hoài Trung.
- Khối thành viên (MSSV, họ tên, phần phụ trách):
  - 23521360 · Phạm Nguyễn Thanh Sơn · Trưởng nhóm, hợp đồng lõi, triển khai, nâng cao
  - 23520959 · Trần Tuấn Minh · Token, staking, quản trị, phân quyền
  - 22521009 · Võ Thanh Nhàn · Giao diện DApp, demo
  - 23521323 · Lê Gia Quyền · Backend, IPFS, mã hóa
- Góc dưới: Báo cáo cuối kỳ · 08/12/2026.

> Lời nói: Em chào thầy và các bạn. Nhóm em gồm bốn thành viên: Sơn, Minh, Nhàn và Quyền. Đề tài của nhóm là xây dựng một sàn giao dịch phi tập trung dựa trên AMM, theo mô hình của Uniswap V2.

## S02 · Nội dung trình bày
<!-- meta: layout=agenda | speaker=Sơn | tc=- | time=15s -->

1. Bài toán và kiến trúc (Sơn)
2. Hợp đồng lõi AMM (Sơn, TC1)
3. Token và DeFi (Minh, TC4)
4. DApp và video demo (Nhàn, TC2)
5. IPFS và mã hóa (Quyền, TC3)
6. Nâng cao và kết luận (Sơn)

> Lời nói: Bài trình bày đi theo đường đi của một giao dịch: từ bài toán, hợp đồng lõi, token, giao diện, lưu trữ trên IPFS, rồi đến phần nghiên cứu nâng cao. Phần nào do ai làm thì người đó trình bày.

## S03 · Sàn tập trung và sàn phi tập trung khác nhau ở chỗ ai giữ tiền
<!-- meta: layout=two-col | speaker=Sơn | tc=- | time=35s -->

| | Sàn tập trung (CEX) | DEX của nhóm |
|---|---|---|
| Ai giữ tiền | Sàn giữ | Ví của người dùng |
| Ai đặt giá | Sổ lệnh của sàn | Công thức trong hợp đồng, ai cũng kiểm tra được |
| Sàn đóng cửa hoặc bị hack | Mất tiền, bị khóa rút | Hợp đồng vẫn chạy, rút lúc nào cũng được |

Dòng cuối (accent): Người dùng tự giữ tiền nên giảm được rủi ro đối tác.

Bảng 1. So sánh sàn tập trung và DEX.

> Lời nói: Đầu tiên là bài toán. Khi giao dịch trên sàn tập trung, tiền của mình nằm trong tay sàn, giá do sàn quyết định, và nếu sàn đóng cửa hay bị hack thì người dùng có thể mất tiền hoặc bị khóa rút. Với DEX, tiền luôn nằm trong ví của người dùng, giá do một công thức công khai trong hợp đồng quyết định, và hợp đồng vẫn chạy dù không có ai vận hành. Vì vậy DEX giảm được rủi ro đối tác.

## S04 · Giá trong pool thay đổi theo lượng token được đổi
<!-- meta: layout=diagram | speaker=Sơn | tc=TC1 | time=35s -->

- Pool gồm 2 kho TKA 10.000 | TKB 10.000:
  - **LP** góp 2 token và nhận LP token.
  - **Trader** đưa TKA vào và lấy TKB ra.
  - **Phí** 0,3% ở lại pool.

| Đưa vào | Nhận ra | Thiệt so với giá 1:1 |
|---|---|---|
| 100 TKA | 98,72 TKB | 1,3% |
| 1.000 TKA | 906,61 TKB | 9,3% |

Bảng 2. Ví dụ trên pool demo 10.000 TKA / 10.000 TKB, phí 0,3%.

> Lời nói: Vậy giá trên DEX hình thành thế nào? Pool chứa hai kho token, ở đây là mười nghìn TKA và mười nghìn TKB. Hợp đồng giữ cho tích hai kho không đổi, nên đưa TKA vào thì lấy TKB ra ít hơn tương ứng. Như bảng bên phải, đổi 100 TKA thì nhận gần 99 TKB, nhưng đổi 1.000 TKA thì chỉ nhận khoảng 907. Lệnh càng lớn thì giá càng bất lợi, và giao diện của nhóm cho người dùng thấy con số này trước khi bấm.

## S05 · Kiến trúc hệ thống
<!-- meta: layout=diagram | speaker=Sơn | tc=- | time=45s -->

- **Người dùng + ví** (MetaMask hoặc Brave Wallet) → ký giao dịch → **DApp React**.
- Công nghệ ghi dưới tên từng khối: DApp (React, wagmi), Blockchain (Solidity, OpenZeppelin), Backend (FastAPI, web3.py), IPFS (Kubo), Auditor CLI (Python).
- **DApp** → đọc giá và gửi giao dịch → **Blockchain**: 9 hợp đồng (pool, router, 3 token, staking, bỏ phiếu, timelock, phân quyền).
- **Backend FastAPI** ← nghe sự kiện Swap ← Blockchain. Backend → đẩy biên lai mã hóa → **IPFS**, rồi ghi CID lên chuỗi.
- **Auditor CLI** → tải biên lai từ IPFS → giải mã bằng khóa RSA.

Hình 1. Kiến trúc hệ thống. Token chỉ nằm trong hợp đồng và ví người dùng, backend không giữ token.

> Lời nói: Đây là kiến trúc tổng thể. Người dùng ký bằng ví, giao diện React đọc giá và gửi giao dịch lên blockchain, nơi có chín hợp đồng viết bằng Solidity. Khi có lệnh swap, backend FastAPI nghe sự kiện, tạo biên lai, mã hóa rồi đẩy lên IPFS. Auditor có thể tải biên lai về và giải mã bằng khóa riêng. Điểm quan trọng là backend không giữ token nào, tiền chỉ đi giữa ví người dùng và hợp đồng.

## S06 · Một lệnh swap lớn đi qua hệ thống như thế nào
<!-- meta: layout=steps | speaker=Sơn | tc=- | time=45s -->

1. **Nhập số lượng** | DApp đọc giá mới nhất từ hợp đồng
2. **Chạy thử** | Giao dịch sẽ lỗi thì báo ngay, chưa tốn gas
3. **Ví ký và gửi** | Router chuyển token vào pool
4. **Pool khớp lệnh** | Tính theo x·y = k, phát sự kiện Swap
5. **Backend nghe sự kiện** | Lệnh lớn: tạo biên lai và mã hóa
6. **Lưu lên IPFS** | Mã CID của biên lai được ghi lên chuỗi
7. **Xem lại** | Trang Lịch sử tải và giải mã biên lai

Hình 2. Luồng xử lý một lệnh swap lớn, từ lúc nhập đến lúc xem lại biên lai.

> Lời nói: Để dễ hình dung, mình đi theo một lệnh swap lớn. Người dùng nhập số lượng, giao diện đọc giá từ hợp đồng và chạy thử giao dịch, nếu sẽ lỗi thì báo ngay. Sau đó ví ký, router chuyển token vào pool, pool tính theo công thức và phát ra sự kiện. Backend bắt được sự kiện, thấy đây là lệnh lớn nên tạo biên lai, mã hóa, đưa lên IPFS và ghi mã lên chuỗi. Cuối cùng người dùng mở trang Lịch sử là xem lại được biên lai.

## S07 · Ba nghiệp vụ chính: góp vốn, đổi token, rút vốn
<!-- meta: layout=table | speaker=Sơn | tc=TC1 | time=40s -->

| Nghiệp vụ | Người dùng đưa | Người dùng nhận |
|---|---|---|
| Góp vốn (`addLiquidity`) | TKA + TKB theo tỉ lệ pool | LP token |
| Đổi token (`swapTokens`) | Token vào | Token ra, đã trừ phí 0,3% |
| Rút vốn (`removeLiquidity`) | LP token | TKA + TKB kèm phần phí đã tích lũy |

Bảng 3. Ba nghiệp vụ chính.

> Lời nói: Phần lõi có ba nghiệp vụ đúng như đề bài. Góp vốn: người dùng đưa cả hai token theo tỉ lệ của pool và nhận về LP token. Đổi token: đưa một loại vào, nhận loại kia ra, đã trừ phí 0,3%. Rút vốn: trả LP token và nhận lại hai token, kèm phần phí tích lũy trong thời gian góp.

## S08 · Các ràng buộc kiểm tra trong hợp đồng
<!-- meta: layout=table | speaker=Sơn | tc=TC1 | time=35s -->

| Ràng buộc | Giao dịch bị hủy khi | Bảo vệ ai |
|---|---|---|
| **Đủ thanh khoản** | Pool không đủ token để trả | Trader, pool |
| **Trượt giá** | Nhận được ít hơn mức tối thiểu đã đặt | Trader |
| Trượt giá khi góp, rút | Tỉ lệ pool đổi quá mức cho phép | LP |
| Hết hạn | Lệnh chờ quá lâu mới được khớp | Trader |
| Phí tối đa 1% | Đề xuất đặt phí cao hơn 1% | Mọi người |
| Chống gọi lặp | Hợp đồng bị gọi lồng để rút hai lần | Pool |

Bảng 4. Ràng buộc trong hợp đồng.

> Lời nói: Để bảo vệ người dùng, hợp đồng có sáu ràng buộc. Hai ràng buộc đề bài yêu cầu là pool phải đủ thanh khoản, và kiểm tra trượt giá: nếu số nhận được thấp hơn mức tối thiểu người dùng đặt thì giao dịch bị hủy. Ngoài ra còn kiểm tra hạn của lệnh, giới hạn phí tối đa 1%, và chống tấn công gọi lặp.

## S09 · Kiểm thử và triển khai lên Sepolia
<!-- meta: layout=shot-right | speaker=Sơn | tc=TC1 | time=35s -->

- 141 test hợp đồng viết bằng Foundry, có test ngẫu nhiên: tích hai kho không bao giờ giảm sau swap.
- Test chạy qua **97,9%** số dòng code hợp đồng. Mỗi lần đổi code, GitHub Actions tự chạy lại test.
- 9 hợp đồng trên Sepolia, mã nguồn công khai trên Etherscan.

![Hình 3. Mã nguồn router đã được xác minh trên Etherscan](../screens/s2-router-verified.png)

> Lời nói: Về kiểm thử, nhóm có 141 test cho hợp đồng, trong đó có test ngẫu nhiên để chắc rằng tích hai kho không bao giờ giảm sau swap. Test chạy qua gần 98% số dòng code và tự chạy lại mỗi lần đổi code. Cả chín hợp đồng đã được triển khai lên mạng thử Sepolia và công khai mã nguồn trên Etherscan. Tiếp theo, bạn Minh sẽ trình bày phần token.

---

## S10 · Các token trong hệ thống
<!-- meta: layout=table | speaker=Minh | tc=TC4 | time=40s -->

| Token | Loại | Dùng để |
|---|---|---|
| TKA, TKB | ERC-20 | Cặp được giao dịch; ai cũng nhận thử được 1.000 token mỗi ngày |
| LP | ERC-20 | Chứng nhận phần vốn góp; tạo khi góp, hủy khi rút |
| DEX | ERC-20, có phiếu bầu | Phần thưởng staking và quyền bỏ phiếu |

Bảng 5. Token trong hệ thống.

> Lời nói: Em xin trình bày phần token. Hệ thống có bốn token, đều theo chuẩn ERC-20. TKA và TKB là cặp được giao dịch, ai cũng có thể nhận thử 1.000 token mỗi ngày. LP token là giấy chứng nhận phần vốn góp, được tạo ra khi góp và bị hủy khi rút. Còn DEX là token thưởng, đồng thời dùng để bỏ phiếu.

## S11 · LP nhận thu nhập từ phí swap và staking
<!-- meta: layout=shot-pair | speaker=Minh | tc=TC4 | time=45s -->

- **Thu phí:** 0,3% mỗi lệnh swap ở lại pool. Khi rút, LP nhận lại nhiều token hơn lúc góp.
- **Staking:** gửi LP token vào hợp đồng staking để nhận thêm DEX theo thời gian.

![Hình 4. Rút thanh khoản: nhận lại vốn kèm phí](../screens/b3-remove-liquidity.png)
![Hình 5. Staking: phần thưởng DEX đang tích lũy](../screens/b3-farm-claim.png)

> Lời nói: Người góp vốn có hai nguồn thu. Thứ nhất là phí: mỗi lệnh swap để lại 0,3% trong pool, nên khi rút, LP nhận lại nhiều hơn lúc góp, như hình bên trái. Thứ hai là staking: LP gửi LP token vào hợp đồng staking để nhận thêm token DEX theo thời gian, hình bên phải là phần thưởng đang tích lũy.

## S12 · Đổi phí qua bỏ phiếu và timelock
<!-- meta: layout=shot-right | speaker=Minh | tc=TC4 | time=45s -->

- Đề xuất → Bỏ phiếu → Chờ timelock → Thực thi.
- Cần 1.000 DEX để tạo đề xuất. Timelock giữ thay đổi một khoảng thời gian trước khi có hiệu lực, để mọi người kịp xem.
- Kết quả demo: phí **30 → 25 bp** (0,3% → 0,25%).

![Hình 6. Đề xuất giảm phí xuống 0,25% đã được bỏ phiếu và thực thi](../screens/b6-governance-executed.png)

> Lời nói: Phí giao dịch không do admin quyết định mà do cộng đồng bỏ phiếu. Ai có từ 1.000 DEX thì tạo được đề xuất, mọi người bỏ phiếu, sau đó thay đổi phải chờ qua timelock rồi mới có hiệu lực, để mọi người kịp xem. Trong demo, nhóm đã đề xuất và thực thi thành công việc giảm phí từ 0,3% xuống 0,25%.

## S13 · Phân quyền theo vai trò, lưu trên hợp đồng
<!-- meta: layout=table | speaker=Minh | tc=TC3 | time=30s -->

| Vai trò | Được làm gì | Ai giữ |
|---|---|---|
| Quản lý token list | Cập nhật danh sách token | Admin |
| Ghi biên lai | Ghi mã biên lai lên chuỗi | Ví của backend |
| Kiểm toán (auditor) | Đọc mọi biên lai | Người được cấp, thu hồi được |

Bảng 6. Phân quyền theo vai trò.

> Lời nói: Cuối cùng là phân quyền. Có ba vai trò: quản lý danh sách token, ghi biên lai và kiểm toán. Các quyền này lưu ngay trên hợp đồng chứ không nằm trên server, nên ai có quyền gì đều kiểm tra được công khai. Tiếp theo, bạn Nhàn sẽ giới thiệu giao diện.

---

## S14 · Màn Swap
<!-- meta: layout=shot-right | speaker=Nhàn | tc=TC2 | time=45s -->

- DApp có 4 màn: Swap, Pool, Lịch sử, Quản trị. Mọi thao tác ký bằng ví.
- Tỉ giá và số nhận tối thiểu cập nhật ngay khi gõ.
- Price impact và trượt giá hiện rõ trước khi bấm.
- Giao dịch được chạy thử trước khi mở ví; nếu sẽ lỗi thì báo ngay, không tốn gas.

![Hình 7. Màn Swap: báo giá, price impact, phí và số nhận tối thiểu trước khi ký](../screens/b6-fee-025.png)

> Lời nói: Em xin giới thiệu giao diện. DApp có bốn màn hình: Swap, Pool, Lịch sử và Quản trị, mọi thao tác đều ký bằng ví. Ở màn Swap, khi nhập số lượng thì tỉ giá, price impact, phí và số nhận tối thiểu cập nhật ngay. Trước khi mở ví, giao diện chạy thử giao dịch, nếu sẽ lỗi thì báo ngay bằng tiếng Việt và người dùng không mất phí gas.

## S15 · Màn Pool
<!-- meta: layout=shot-pair | speaker=Nhàn | tc=TC2 | time=35s -->

![Hình 8. Tổng giá trị trong pool, phần sở hữu, phí tích lũy, thưởng dự kiến](../screens/b3-pool-dashboard.png)
![Hình 9. Biểu đồ giá đọc từ lịch sử pool trên chuỗi](../screens/b3-price-chart.png)

> Lời nói: Màn Pool dành cho người góp vốn. Bên trái là tổng giá trị trong pool, phần sở hữu của mình, phí đã tích lũy và phần thưởng dự kiến. Bên phải là biểu đồ giá, dựng từ lịch sử giao dịch trên chuỗi.

## S16 · Video demo
<!-- meta: layout=video | speaker=Nhàn | tc=TC2 | time=3:30 -->

Slide chỉ có một câu dẫn, sau đó người nói chuyển sang cửa sổ trình phát video (không nhúng video vào slide). Nội dung slide:

- Câu dẫn (cỡ lớn, giữa slide): "Sau đây là video demo toàn bộ luồng trên Anvil, có phụ đề."
- Dòng phụ nhỏ liệt kê 6 cảnh trong video, theo thứ tự:

1. Swap và cảnh báo sandwich
2. Góp thanh khoản, xem dashboard
3. Stake, nhận thưởng, rút
4. Swap lớn → biên lai lên IPFS → mở lại trên trang Lịch sử
5. Auditor bị từ chối → được cấp quyền → đọc được
6. Bỏ phiếu đổi phí 30 → 25 bp

> Lời nói: Sau đây nhóm em xin chiếu video demo toàn bộ luồng, có phụ đề. (Chuyển sang cửa sổ video. Chiếu xong:) Tiếp theo, bạn Quyền sẽ trình bày phần IPFS và mã hóa.

---

## S17 · Dữ liệu lưu trên IPFS
<!-- meta: layout=table | speaker=Quyền | tc=TC3 | time=40s -->

| Dữ liệu | Định dạng | Ai tạo |
|---|---|---|
| Danh sách token | JSON | Admin |
| Logo token | PNG/SVG | Admin |
| Biên lai giao dịch lớn | JSON đã mã hóa | Backend, tự động |
| Đề xuất đổi phí | PDF | Người đề xuất |

Bảng 7. Dữ liệu trên IPFS. Trên chuỗi chỉ lưu mã nội dung (CID) của file.

> Lời nói: Em xin trình bày phần lưu trữ. Hệ thống lưu bốn loại dữ liệu trên IPFS: danh sách token dạng JSON, logo dạng ảnh, biên lai giao dịch đã mã hóa và tài liệu đề xuất dạng PDF. Trên chuỗi chỉ lưu mã CID, giống như dấu vân tay của file. Chỉ cần sửa một byte thì mã này đổi, nên không ai sửa lén được.

## S18 · Biên lai cho giao dịch lớn
<!-- meta: layout=shot-right | speaker=Quyền | tc=TC3 | time=45s -->

- Lệnh swap từ 2% lượng token trong pool → backend tự tạo biên lai.
- Biên lai được mã hóa AES-256 rồi đẩy lên IPFS; mã CID được ghi lên chuỗi.
- Ghi chú của trader cũng được mã hóa trước khi rời trình duyệt.
- Trên trang Lịch sử: bấm xem phiếu, trình duyệt tự tải và giải mã.

![Hình 10. Biên lai đã giải mã trên trang Lịch sử](../screens/b4-receipt.png)

> Lời nói: Biên lai được tạo tự động. Khi có lệnh swap từ 2% lượng token trong pool trở lên, backend tạo biên lai, mã hóa bằng AES-256, đẩy lên IPFS và ghi mã CID lên chuỗi. Ghi chú của người dùng cũng được mã hóa trước khi rời trình duyệt. Khi người dùng mở trang Lịch sử và bấm xem phiếu, trình duyệt tự tải và giải mã, như hình bên phải.

## S19 · Ai được đọc biên lai
<!-- meta: layout=shot-pair | speaker=Quyền | tc=TC3 | time=45s -->

- Trader: ký một tin nhắn bằng ví để chứng minh mình là chủ giao dịch, rồi nhận khóa giải mã.
- Auditor: khóa giải mã được mã hóa riêng bằng RSA. Quyền được kiểm tra trên hợp đồng mỗi lần đọc, nên bị thu hồi là mất quyền ngay.

![Hình 11. Ví chưa có quyền auditor bị từ chối](../screens/b5-auditor-denied.png)
![Hình 12. Sau khi được cấp quyền, auditor đọc được](../screens/b5-auditor-granted.png)

> Lời nói: Vậy ai được đọc biên lai? Người giao dịch ký một tin nhắn bằng ví để chứng minh mình là chủ giao dịch, sau đó mới nhận được khóa giải mã. Auditor thì có khóa được mã hóa riêng bằng RSA, và quyền được kiểm tra trên hợp đồng mỗi lần đọc. Hình trên là ví chưa có quyền bị từ chối, hình dưới là sau khi được cấp quyền thì đọc được. Em xin chuyển lại cho bạn Sơn.

---

## S20 · Giao dịch đang chờ thì ai cũng nhìn thấy
<!-- meta: layout=steps | speaker=Sơn | tc=Nâng cao | time=35s -->

1. **Bạn gửi lệnh** | Mua TKB bằng 1.000 TKA, cho phép trượt giá 1%
2. **Lệnh nằm chờ công khai** | Vài giây trước khi vào block, ai cũng đọc được
3. **Bot thấy khoảng hở** | 1% trượt giá là phần bot có thể lấy

- Trượt giá đặt cao để lệnh không bị hủy, nhưng chính khoảng đó tạo cơ hội cho người khác.

Hình 13. Đường đi của một lệnh swap trước khi được khớp.

> Lời nói: Phần nâng cao, nhóm chọn hai bài báo khoa học về hai rủi ro có thật trên các sàn AMM. Rủi ro đầu tiên đến từ việc giao dịch đang chờ thì ai cũng thấy. Khi bạn gửi lệnh mua và cho phép trượt giá 1%, lệnh đó nằm chờ công khai vài giây trước khi vào block. Mức 1% giúp lệnh không bị hủy, nhưng cũng chính là khoảng hở mà bot có thể lợi dụng.

## S21 · Sandwich attack: kẹp lệnh của bạn ở giữa
<!-- meta: layout=steps | speaker=Sơn | tc=Nâng cao | time=45s -->

1. **Bot mua trước** | Đẩy giá TKB lên
2. **Lệnh của bạn khớp** | Giá đã cao hơn, nhưng vẫn trong 1% nên không bị hủy
3. **Bot bán ngay sau** | Chốt lời phần chênh lệch

- Ví dụ trên pool demo, lệnh 1.000 TKA, trượt giá 1%: bot lời **10,61 TKA**, bạn nhận ít hơn 9,07 TKB.
- Zhou et al. (IEEE S&P 2021) tính được lệnh tấn công tối ưu và chỉ ra: **trượt giá càng thấp, bot càng khó có lời**.

Hình 14. Ba bước của một sandwich attack.

> Lời nói: Cách bot lợi dụng gọi là sandwich attack, tức là kẹp lệnh của bạn ở giữa. Bot mua trước để đẩy giá lên, lệnh của bạn vẫn khớp vì còn trong mức 1%, rồi bot bán ngay sau để chốt lời. Trên pool demo của nhóm, với lệnh 1.000 TKA, bot lời khoảng 10,6 TKA. Bài báo của Zhou và cộng sự tính được lệnh tấn công tối ưu, và chỉ ra rằng trượt giá đặt càng thấp thì bot càng khó có lời.

## S22 · Nhóm tái lập bài báo và cảnh báo ngay trên màn Swap
<!-- meta: layout=shot-right | speaker=Sơn | tc=Nâng cao | time=45s -->

| | Bài báo | Nhóm |
|---|---|---|
| Lời của kẻ tấn công (ETH) | 0,08 | 0,08 |
| Lệnh nhỏ nhất bị tấn công có lời (ETH) | 24,26 | 24,26 |
| Chạy thật trên chuỗi, khớp mô hình | | 15/15 |

Bảng 8. Tái lập Zhou et al. (arXiv 2009.14021v1, Fig. 5 và 7).

- **Đề xuất của nhóm:** DApp tính mức trượt giá an toàn cho từng lệnh, cảnh báo và cho chọn bằng 1 nút.

![Hình 15. Cảnh báo sandwich trên màn Swap](../screens/b2-sandwich-warning.png)

> Lời nói: Nhóm tái lập các con số trong bài báo trên code của mình và ra đúng các giá trị đó; chạy thật trên chuỗi thì 15 trên 15 trường hợp khớp với mô hình. Từ kết quả này, nhóm đưa vào sản phẩm: màn Swap tự tính mức trượt giá an toàn cho từng lệnh, hiện cảnh báo, và người dùng chỉ cần bấm một nút để dùng mức đó.

## S23 · LP bị thiệt khi giá bên ngoài thay đổi
<!-- meta: layout=steps | speaker=Sơn | tc=Nâng cao | time=35s -->

1. **Giá ngoài thị trường đổi** | Ví dụ TKA tăng trên sàn lớn
2. **Pool vẫn giữ giá cũ** | Pool chỉ đổi giá khi có người giao dịch
3. **Arbitrageur mua rẻ từ pool** | Phần chênh lệch là thiệt hại của LP

- Phí 0,3% bù lại một phần. Câu hỏi: **phí cố định có đủ bù không?**

Hình 16. Cách LP mất tiền cho arbitrageur.

> Lời nói: Rủi ro thứ hai thuộc về người góp vốn. Khi giá TKA trên sàn lớn tăng, pool vẫn giữ giá cũ vì pool chỉ đổi giá khi có người giao dịch. Arbitrageur sẽ mua TKA rẻ từ pool rồi bán ra ngoài, phần chênh lệch đó là thiệt hại của LP. Phí 0,3% bù lại được một phần, câu hỏi là phí cố định có đủ bù hay không.

## S24 · Bài báo đo được thiệt hại đó, và phí cố định không đủ khi giá biến động mạnh
<!-- meta: layout=table | speaker=Sơn | tc=Nâng cao | time=40s -->

- Milionis et al. (arXiv 2208.06046v6) gọi thiệt hại này là LVR. Nó tăng theo **bình phương** độ biến động: biến động gấp đôi, thiệt hại gấp 4.
- Mô phỏng của nhóm (1 triệu block) khớp bài báo: **3,114** so với lý thuyết 3,125 bp/ngày.

| Độ biến động mỗi ngày | Lãi hoặc lỗ ròng của LP với phí cố định 30 bp |
|---|---|
| 5% | Lãi 8,6 bp/ngày |
| 20% | Lỗ 8,9 bp/ngày |

Bảng 9. Kết quả mô phỏng của nhóm với phí cố định.

> Lời nói: Bài báo của Milionis và cộng sự gọi thiệt hại này là LVR, và chỉ ra nó tăng theo bình phương độ biến động: giá biến động gấp đôi thì thiệt hại gấp bốn. Nhóm viết mô phỏng một triệu block và ra 3,114, rất sát con số lý thuyết 3,125. Với phí cố định 0,3%, khi thị trường ổn định thì LP vẫn lãi, nhưng khi giá biến động 20% một ngày thì LP bắt đầu lỗ.

## S25 · Đề xuất của nhóm: phí tăng khi thị trường biến động
<!-- meta: layout=shot-right | speaker=Sơn | tc=Nâng cao | time=45s -->

- Phí tự tăng khi giá biến động mạnh, giảm khi thị trường yên (từ 0,05% đến 1%).
- Lợi nhuận của arbitrageur giảm **60%** khi biến động 20%/ngày, giảm 44% khi 10%/ngày.
- Chưa phải lúc nào cũng tốt hơn: kém phí cố định ở 3/15 kịch bản. Chạy thật cần nguồn giá từ bên ngoài.

![Hình 17. Lợi nhuận arbitrage (bp/ngày): phí cố định 30 bp và phí động, theo độ biến động giá](assets/lvr-arb.png)

> Lời nói: Từ đó nhóm đề xuất phí động: thị trường biến động mạnh thì phí tăng, thị trường yên thì phí giảm, trong khoảng 0,05% đến 1%. Khi biến động 20% một ngày, lợi nhuận của arbitrageur giảm 60%. Tuy vậy, phí động chưa phải lúc nào cũng tốt hơn: có 3 trên 15 kịch bản nó còn kém phí cố định, và muốn chạy thật thì cần nguồn giá từ bên ngoài. Công thức này là đề xuất của nhóm, bài báo không đưa ra. Còn việc đổi phí trên chuỗi thì đã có sẵn qua bỏ phiếu.

## S26 · Đối chiếu với rubric
<!-- meta: layout=table | speaker=Sơn | tc=TC5 | time=30s | note=cắt được -->

| Tiêu chí | Đã làm | Slide |
|---|---|---|
| TC1 Hợp đồng | 3 nghiệp vụ, 6 ràng buộc, 9 hợp đồng trên Sepolia | S07–S09 |
| TC2 DApp | 4 màn, hơn 10 thao tác on-chain, mã hóa AES và RSA | S14–S16, S19 |
| TC3 IPFS | 4 loại dữ liệu, tải lên và đọc lại, 3 vai trò | S17–S19 |
| TC4 Token | 4 token; thu phí, staking, bỏ phiếu | S10–S12 |
| TC5 Báo cáo | Dưới 30 slide, chữ từ 20 pt, có chú thích, video có phụ đề | Bộ slide này |

Bảng 10. Đối chiếu với rubric.

> Lời nói: Đối chiếu với rubric: hợp đồng có ba nghiệp vụ, sáu ràng buộc và đã chạy trên Sepolia. Giao diện có bốn màn hình và có mã hóa AES, RSA. IPFS lưu bốn loại dữ liệu và có phân quyền. Có bốn token với ba nghiệp vụ sử dụng. Cột bên phải là slide minh chứng cho từng phần.

## S27 · Kết luận
<!-- meta: layout=two-col | speaker=Sơn | tc=- | time=30s -->

| Đã đạt | Hướng phát triển |
|---|---|
| DEX không lưu ký, chạy trên Sepolia | Nhiều cặp token, swap qua nhiều pool |
| 190 test tự động, 8/8 giao dịch thử thành công | Nguồn giá ngoài cho phí động |
| Tái lập 2 bài báo, đưa 1 kết quả vào sản phẩm | Kiểm toán bảo mật độc lập |

Dòng cuối, cỡ lớn: **Cảm ơn thầy và các bạn đã lắng nghe.**

> Lời nói: Tóm lại, nhóm đã xây dựng một DEX không lưu ký chạy trên Sepolia, có 190 test tự động, và tái lập được hai bài báo, đưa một kết quả vào sản phẩm. Hướng phát triển tiếp theo là hỗ trợ nhiều cặp token, dùng nguồn giá ngoài cho phí động, và kiểm toán bảo mật độc lập. Nhóm em xin cảm ơn thầy và các bạn đã lắng nghe.

---

## S28 · Phụ lục: Bảng chữ viết tắt
<!-- meta: layout=appendix | speaker=- | tc=TC5 | time=0 -->

| Viết tắt | Nghĩa |
|---|---|
| AMM | Nhà tạo lập thị trường tự động |
| DEX / CEX | Sàn phi tập trung / tập trung |
| LP | Người góp thanh khoản |
| bp | Basis point = 0,01% |
| ERC-20 | Chuẩn token trên Ethereum |
| IPFS / CID | Lưu trữ phi tập trung / mã nội dung |
| AES / RSA | Mã hóa đối xứng / bất đối xứng |
| LVR | Thiệt hại của LP do arbitrage |
| CI | Tự động chạy test khi đổi code |

Bảng 11. Chữ viết tắt.

## S29 · Phụ lục: Tài liệu tham khảo
<!-- meta: layout=appendix | speaker=- | tc=TC5 | time=0 -->

1. Adams, H., Zinsmeister, N., Robinson, D. (2020). *Uniswap v2 Core*.
2. Zhou, L., Qin, K., Ferreira Torres, C., Le, D. V., Gervais, A. (2021). *High-Frequency Trading on Decentralized On-Chain Exchanges*. IEEE S&P. arXiv 2009.14021v1.
3. Milionis, J., Moallemi, C. C., Roughgarden, T., Zhang, A. L. (2022). *Automated Market Making and Loss-Versus-Rebalancing*. arXiv 2208.06046v6.
4. Milionis, J., Moallemi, C. C., Roughgarden, T. (2023). *Automated Market Making and Arbitrage Profits in the Presence of Fees*. arXiv 2305.14604v2.
5. Damsker, A. (2024). *Understanding DeFi*. O'Reilly Media.
6. Kok, A. S. (2024). *Hands-On Blockchain for Python Developers*. Packt.
7. Slide bài giảng Công nghệ Blockchain, Khoa HTTT, Trường ĐH CNTT.
8. OpenZeppelin Contracts 5.x documentation.

---

## C. Việc còn mở trước khi dựng PPTX

- [x] Chiếu bằng LibreOffice Impress trên chính máy này (đã có font Inter). Vẫn xuất thêm PDF làm dự phòng.
- [x] S16 chỉ một câu dẫn, video mở ở cửa sổ riêng. Video quay sau khi xong slide.
- [ ] Rà chính tả toàn file (TC5).
