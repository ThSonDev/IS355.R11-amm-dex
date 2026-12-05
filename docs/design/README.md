# FE-02 · Wireframe AMM DEX

Bốn wireframe desktop dưới đây dùng dữ liệu minh họa. Các màn hình, thành phần và trạng thái là đầu vào cho FE-11, FE-20, FE-21 và FE-23. Đối chiếu luồng với [kiến trúc frontend](../ARCHITECTURE.md#7-frontend) và [kế hoạch FE-02](../plan/NHAN.PLAN.md#w0-nhan).

| Màn hình | Wireframe | Tình huống minh họa |
| --- | --- | --- |
| Swap | [swap.png](wireframes/swap.png) | Ví Anvil muốn đổi 250 TKA. Báo giá đã có, cần duyệt đúng số TKA trước khi đổi. |
| Pool | [pool.png](wireframes/pool.png) | Nhà cung cấp thanh khoản xem vị thế LP, so sánh phí trước và sau swap, và quản lý DEX thưởng. |
| Governance | [governance.png](wireframes/governance.png) | Ví đã tự ủy quyền và đủ ngưỡng tạo đề xuất. Một đề xuất đang bỏ phiếu và một đề xuất đang chờ Timelock. |
| History & Receipts | [history-receipts.png](wireframes/history-receipts.png) | Bảng hiển thị ba tình trạng biên lai. Khu tra cứu auditor minh họa lỗi quyền khi tra một giao dịch khác. |

## Thành phần dùng chung

| Thành phần | Quy tắc |
| --- | --- |
| Header | Giữ logo, bốn mục điều hướng, Faucet, tên mạng và ví ở cùng vị trí. Mục hiện tại có nền và trạng thái `aria-current`. Ví chưa kết nối hiện nút **Kết nối ví**. Mạng ngoài Anvil/Sepolia hiện cảnh báo có chữ và chặn thao tác ghi. |
| Card | Một tiêu đề, nhóm thông tin liên quan, hành động đặt ngay dưới dữ liệu mà hành động sử dụng. Khi cần, giữ chỗ cho trạng thái đang tải, trống và lỗi. |
| Nút | Nút chính có nền xanh, dùng cho bước tiếp theo trong mỗi nhóm. Nút phụ dùng viền cho thao tác như chọn tệp hoặc đổi tab. Nút bị vô hiệu hóa có lý do bằng chữ ở gần. Điều khiển được bằng bàn phím và có viền focus rõ. |
| Ô số token | Hiện tên token, số dư khả dụng và **MAX** cho tài sản đầu vào có thể chi tiêu. Hiện rõ ô chỉ đọc như báo giá đầu ra. Với ô ghép cặp ở Pool, số thứ hai phản ánh tỷ lệ dự trữ. |
| Toast giao dịch | Hiện tên thao tác và trạng thái bằng chữ. Khi có tx hash, hiện link giao dịch trên Sepolia hoặc mã để sao chép trên Anvil. Giữ lỗi đủ lâu để đọc và chỉ dẫn cách tiếp tục ngay tại hành động. |
| Bảng | Tiêu đề cột và đơn vị rõ ràng. Hàng có liên kết ghi rõ đích đến. Bảng hẹp có thể cuộn ngang để giữ đủ cột. |

| Vai trò màu | Màu chữ / nền |
| --- | --- |
| Nội dung | `#162436` / `#FFFFFF` |
| Nhãn phụ | `#47566A` / `#F8FAFC` |
| Nền trang / viền | `#F1F5F9` / `#DCE4EE` |
| Nút chính | `#FFFFFF` / `#174E92` |
| Liên kết, mục đang chọn, thông tin | `#154889` / `#E5EFFF` |
| Cảnh báo | `#693A0C` / `#FFF4DE` |
| Thành công | `#166345` / `#E5F6ED` |
| Lỗi giao dịch | `#8B2531` / `#FDEDF0` |

Các cặp màu chữ trong bảng đạt tỷ lệ tương phản ít nhất 4,5:1. Dùng nhãn như **Đang tạo**, **Đã giải mã** và **Không có quyền** cùng màu trạng thái. Dùng font hệ thống của thiết bị trong giao diện.

## Dữ liệu và hành động

| Khu vực | Hiển thị và nguồn đọc | Hành động và đích đến |
| --- | --- | --- |
| Header | Tài khoản và chain từ ví. Tên và logo token từ `DEXRegistry.tokenListCID()` và danh sách JSON qua IPFS gateway. | Kết nối, đổi mạng và ngắt ví qua MetaMask. Faucet gọi `TestToken.faucet()` trên TKA hoặc TKB; khi gặp `FaucetCooldown`, hiện thời gian chờ. |
| Swap | `balanceOf()`, `allowance()`, `AMMRouter.getAmountOut()` mỗi block và khi đổi số nhập. Tính tỷ giá, tác động giá và phí từ báo giá, `AMMPair.getReserves()` và `feeBps()`. Nhận tối thiểu dựa trên trượt giá, mặc định 0,5%. | Đảo chiều và MAX cập nhật ô nhập. Duyệt đúng lượng cần dùng bằng `approve(router, amountIn)`. Đổi gọi `AMMRouter.swapTokens()`. Nếu memo được bật cho giao dịch lớn, sau khi có tx hash yêu cầu ký rồi gửi `POST /receipts/memo`. |
| Pool · Thêm và rút | Lấy dự trữ từ `getReserves()`, tự điền theo `AMMRouter.quote()`. Dùng `AMMPair.balanceOf()` và `totalSupply()` để tính vị thế, ước lượng số LP khi thêm và số TKA/TKB khi rút. | Tab Thêm yêu cầu duyệt từng token khi cần rồi gọi `addLiquidity()`. Tab Rút thay hai ô token bằng mức 25/50/75/100% LP và số token dự kiến trả về. Duyệt LP cho router khi cần rồi gọi `removeLiquidity()`. Cả hai dùng mức tối thiểu theo trượt giá và deadline theo block. |
| Pool · Dashboard | Đọc dự trữ, `feeBps()`, `feeAccrued0()`, `feeAccrued1()` và tổng cung LP. Tính tỷ giá hai chiều, TVL quy TKB, `k`, `√k / tổng LP`, phí tích lũy, Fee APR và phí phần bạn theo mục 7. Dùng block của `SwapExecuted` gần nhất để xác định điểm so sánh trước/sau theo dữ liệu chain có sẵn. | Khu vực chỉ đọc. Hiện dấu gạch và lý do khi thiếu dữ liệu trước/sau hoặc chưa có swap. |
| Pool · Farm | `StakingRewards.balanceOf()`, `totalSupply()`, `earned()`, `rewardRate()` và `periodFinish()` cho số stake, phần thưởng, DEX/ngày và thời gian còn lại. | Cấp allowance LP cho `StakingRewards` khi cần rồi gọi `stake()`. Unstake gọi `withdraw()`, Claim gọi `getReward()`, Exit gọi `exit()` để rút stake và nhận thưởng. |
| Governance · Quyền, tạo đề xuất | Dùng `DEXToken.balanceOf()`, `getVotes()`, `delegates()` và `DEXGovernor.proposalThreshold()`. Hiện form khi đủ ngưỡng. Sau khi tải PDF, dùng CID để hiện link xem lại. | **Kích hoạt** gọi `delegate(self)`. **Ký và tải PDF** ký message rồi gửi `POST /proposals/upload`. **Gửi đề xuất** gọi `propose()` sau khi nhận CID. |
| Governance · Danh sách, vote, thực thi | Đọc `ProposalCreated` từ block triển khai, trích CID từ description. Dùng `state()`, `proposalVotes()`, `proposalSnapshot()`, `proposalDeadline()`, `proposalEta()` và `hasVoted()`. | Active cho chọn `castVote()`. Succeeded cho `queue()`. Queued hiện đếm ngược rồi bật `execute()`. Queue và Execute dùng hash của description gốc từ event. Hiện phí mới sau khi thực thi. |
| History · Lịch sử | Lọc `AMMRouter.SwapExecuted` theo trader từ block triển khai. Dùng timestamp của block, lượng vào/ra và tx hash để hiển thị bảng. Tra CID với `DEXRegistry.getReceipt(txHash)`. | Mở explorer khi có (Sepolia) hoặc sao chép hash. Link IPFS mở file mã hóa. Giao dịch lớn chưa có CID hiện **Đang tạo…**. Giao dịch không đủ điều kiện hiện **Không có biên lai**. |
| History · Chi tiết, auditor | Đọc envelope từ IPFS gateway. Hiện giao dịch, phí, memo, CID và link Registry sau khi giải mã. | **Xem phiếu** lấy nonce từ `GET /auth/nonce`, yêu cầu ví ký, gọi `POST /receipts/key` rồi giải mã trong trình duyệt bằng Web Crypto. Trader xem phiếu của mình; auditor nhập tx hash và backend kiểm tra quyền. Lỗi 403 có hướng dẫn đổi ví. **Tải JSON** tải nội dung đã giải mã. |

## Trạng thái Swap

Tính tác động giá riêng với phí. Cảnh báo khi tác động giá trên 1%, dùng mức lỗi khi trên 5% và cảnh báo riêng khi người dùng đặt trượt giá trên 5%. Báo giá mới phải được chấp nhận nếu lệch quá dung sai so với giá đang hiển thị. Khi gửi swap, dùng deadline bằng timestamp của block mới nhất cộng 20 phút. Dùng ngưỡng giao dịch lớn của dự án (mặc định 2% dự trữ token đầu vào trước swap) để hiển thị nhãn và áp dụng memo.

| Khi nào | Nút chính | Phản hồi và bước tiếp theo |
| --- | --- | --- |
| Chưa kết nối | **Kết nối ví** | Mở trình chọn ví. Sau khi kết nối, kiểm tra mạng. |
| Sai mạng | **Đổi mạng** | Hiện cảnh báo và cho chọn Anvil hoặc Sepolia. Sau khi đổi, đọc lại số dư và allowance. |
| Chưa nhập hoặc số lượng không hợp lệ | **Nhập số lượng** (khóa) | Cho nhập lượng dương. Ô báo giá để trống đến khi có dữ liệu hợp lệ. |
| Đang tải báo giá hoặc báo giá lỗi | **Đang lấy báo giá…** (khóa) hoặc **Thử lại** | Giữ số đã nhập. Khi lỗi, cho thử lấy báo giá lại trước khi đổi. |
| Thiếu số dư | **Không đủ số dư TKA/TKB** (khóa) | Hiện số dư cạnh ô nhập và cho sửa lượng hoặc dùng MAX. |
| Thiếu allowance | **Duyệt TKA/TKB** | Duyệt đúng lượng đầu vào. Đọc lại allowance sau khi giao dịch duyệt xác nhận. |
| Sẵn sàng | **Đổi token** | Đọc lại báo giá. Nếu hợp lệ, simulate rồi yêu cầu ký swap với lượng nhận tối thiểu và deadline theo block. |
| Chờ ký MetaMask | **Đang chờ ký…** (khóa) | Toast nêu rõ đang duyệt token hay đang đổi. Từ chối ký trả về bước trước và giữ số đã nhập. |
| Đã gửi và chờ xác nhận | **Đang xử lý…** (khóa) | Hiện tên giao dịch và tx hash. Khi timeout, tra receipt bằng hash trước khi cho gửi lại. |
| Giá vượt trượt giá | **Xem báo giá mới** | Giá thay đổi trước khi gửi thì yêu cầu xác nhận báo giá mới. Nếu giao dịch revert vì slippage thì giữ số nhập, hiện lỗi và cho báo giá lại. |
| Đổi thành công | **Nhập số lượng** sau khi xóa ô nhập | Toast **Đổi token thành công**, hiện mã/link giao dịch, làm mới số dư và dữ liệu. Với giao dịch lớn, có thể kiểm tra biên lai trong History. |

Ví dụ nội dung toast cho cùng một giao dịch gồm **Chờ ký đổi token**, **Đang xác nhận đổi token**, **Đổi token thành công · Xem giao dịch** và **Đổi token thất bại · Giá vượt mức trượt giá**. Toast thành công hoặc thất bại thay thế toast đang xử lý khi đã nhận receipt.

## Checklist duyệt

- Mở cả bốn PNG ở kích thước trình chiếu và kiểm tra tiêu đề, nút chính, cảnh báo và cột bảng.
- Đọc Swap từ **Duyệt TKA** đến **Đổi token** qua bảng trạng thái. Xác minh khác biệt giữa chờ ký, đã gửi và lỗi trượt giá.
- Đối chiếu ba phần của Pool, luồng PDF → vote → Timelock và ba tình trạng biên lai với [kiến trúc](../ARCHITECTURE.md).
- Nhờ nhóm duyệt bố cục, thuật ngữ và các bước chuyển trạng thái trước khi làm các trang tương ứng.
