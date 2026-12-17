---
university: ĐẠI HỌC QUỐC GIA THÀNH PHỐ HỒ CHÍ MINH
school: TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN
faculty: KHOA HỆ THỐNG THÔNG TIN
author: Phạm Nguyễn Thanh Sơn – 23521360
author: Trần Tuấn Minh – 23520959
author: Lê Gia Quyền – 23521323
author: Võ Thanh Nhàn – 22521009
type: BÁO CÁO ĐỒ ÁN MÔN HỌC
title: Xây dựng sàn giao dịch phi tập trung (DEX) dựa trên AMM
title_en: Building an AMM-based decentralized exchange
program: MÔN CÔNG NGHỆ BLOCKCHAIN – IS355.R11
advisor: ThS. HÀ LÊ HOÀI TRUNG
place_date: TP. HỒ CHÍ MINH, THÁNG 12 NĂM 2026
doc_author: Nhóm đồ án IS355.R11
refs: refs.txt
profile: profile.json
---
#! NHẬN XÉT CỦA GIẢNG VIÊN

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

......................................................................................................................

#! LỜI CẢM ƠN

[BẢN TẠM – NHÓM VIẾT LẠI] Nhóm xin chân thành cảm ơn ThS. Hà Lê Hoài Trung đã hướng dẫn và góp ý cho nhóm trong suốt quá trình thực hiện đồ án môn Công nghệ Blockchain. Những góp ý của thầy về phân quyền, mã hóa và cách lưu trữ dữ liệu đã giúp nhóm hoàn thiện thiết kế của hệ thống. Nhóm cũng cảm ơn Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin đã tạo điều kiện để nhóm học tập và thực hiện đồ án. Do kiến thức và thời gian còn hạn chế, báo cáo khó tránh khỏi thiếu sót, nhóm rất mong nhận được góp ý của thầy.

-> TP. Hồ Chí Minh, tháng 12 năm 2026

-> Nhóm thực hiện

#! MỤC LỤC
[[TOC]]
#! DANH MỤC HÌNH
[[LOF]]
#! DANH MỤC BẢNG
[[LOT]]
#! DANH MỤC TỪ VIẾT TẮT
```abbr
ABI | Application Binary Interface – giao diện nhị phân của hợp đồng
AES | Advanced Encryption Standard – chuẩn mã hóa nâng cao
AMM | Automated Market Maker – nhà tạo lập thị trường tự động
API | Application Programming Interface – giao diện lập trình ứng dụng
CI | Continuous Integration – tích hợp liên tục
CID | Content Identifier – mã định danh nội dung trên IPFS
DApp | Decentralized Application – ứng dụng phi tập trung
DEX | Decentralized Exchange – sàn giao dịch phi tập trung
EIP | Ethereum Improvement Proposal – đề xuất cải tiến Ethereum
ERC | Ethereum Request for Comments – chuẩn ứng dụng trên Ethereum
EVM | Ethereum Virtual Machine – máy ảo Ethereum
GCM | Galois/Counter Mode – chế độ mã hóa có xác thực
HKDF | HMAC-based Key Derivation Function – hàm dẫn xuất khóa dựa trên HMAC
IPFS | InterPlanetary File System – hệ thống lưu trữ file ngang hàng
IV | Initialization Vector – giá trị khởi tạo
KMS | Key Management Service – dịch vụ quản lý khóa
LP | Liquidity Provider – nhà cung cấp thanh khoản
LVR | Loss-Versus-Rebalancing – tổn thất so với tái cân bằng
MEV | Maximal Extractable Value – giá trị khai thác được từ việc sắp xếp giao dịch
OAEP | Optimal Asymmetric Encryption Padding – cách đệm cho mã hóa RSA
RBAC | Role-Based Access Control – kiểm soát truy cập dựa trên vai trò
RPC | Remote Procedure Call – gọi thủ tục từ xa
RSA | Rivest–Shamir–Adleman – thuật toán mã hóa khóa công khai
TLS | Transport Layer Security – giao thức bảo mật tầng vận chuyển
TVL | Total Value Locked – tổng giá trị bị khóa trong pool
```
[[MAIN]]
#* TÓM TẮT

Đồ án xây dựng một sàn giao dịch phi tập trung (DEX) dựa trên cơ chế nhà tạo lập thị trường tự động (AMM) với công thức $x \cdot y = k$, theo mô hình Uniswap V2 rút gọn. Mục tiêu là cho người dùng hoán đổi hai token và góp vốn vào pool mà không phải gửi tiền cho một bên trung gian giữ hộ, tức hệ thống có tính không lưu ký.

Hệ thống gồm bốn phần. Phần hợp đồng thông minh viết bằng Solidity với Foundry và OpenZeppelin, gồm pool vừa là LP token, Router kiểm tra trượt giá và hạn chót, hai token thử nghiệm, token DEX để thưởng và bỏ phiếu, hợp đồng staking, hợp đồng quản trị cùng Timelock để cộng đồng đổi phí, và một Registry phân quyền theo vai trò (RBAC). Phần giao diện viết bằng React và wagmi, kết nối ví MetaMask, báo giá theo từng block và có bảng điều khiển pool. Phần Backend viết bằng FastAPI và web3.py, tự tạo biên lai cho giao dịch lớn, mã hóa bằng AES-256-GCM với khóa dẫn xuất qua HKDF và bọc khóa bằng RSA-OAEP cho kiểm toán viên. Phần lưu trữ dùng IPFS cho danh sách token, logo, biên lai và tài liệu đề xuất. Quyền ghi danh sách token và biên lai được kiểm soát bằng vai trò trên chuỗi, tài liệu đề xuất chỉ được đưa lên khi người ký có đủ 1.000 DEX phiếu, còn quyền đọc biên lai được kiểm soát bằng mã hóa và chữ ký ví.

Hệ thống có 141 test Foundry (unit, fuzz, invariant và kiểm thử đầu-cuối quản trị) và 49 test pytest đều đạt, độ phủ dòng mã hợp đồng 97,9%. Toàn bộ 9 hợp đồng được triển khai và xác minh trên testnet Sepolia, 8 giao dịch thử đều thành công; bản demo chạy trên chuỗi cục bộ Anvil.

Phần nâng cao dựa trên ba bài báo khoa học. Với tấn công sandwich, nhóm tái lập đúng các số liệu của Zhou và cộng sự, cho thấy mô hình khớp với kết quả chạy thật trên pool của đồ án tới từng wei ở cả 15 trường hợp thử, và đề xuất mức trượt giá an toàn kèm cảnh báo trên màn Swap. Với tổn thất LVR của nhà cung cấp thanh khoản theo Milionis và cộng sự, mô phỏng của nhóm khớp với công thức của bài báo, cho thấy phí cố định 0,30% bị lỗ khi giá biến động mạnh, và đề xuất một công thức phí động giúp giảm 60% lợi nhuận arbitrage ở mức biến động 20% mỗi ngày.

# TỔNG QUAN {#sec:c1}

## Bối cảnh {#sec:c1-bc}

Phần lớn người dùng tiền mã hóa hiện nay vẫn giao dịch trên các sàn tập trung. Ở đó người dùng phải nạp tiền vào ví của sàn, sàn giữ hộ và khớp lệnh trong hệ thống riêng của mình. Cách này tiện, nhưng người dùng phải tin sàn: nếu sàn gian lận, bị tấn công hay phá sản thì tiền gửi trên sàn có thể mất. Rủi ro phải tin vào một bên trung gian như vậy gọi là rủi ro đối tác (counterparty risk).

Sàn giao dịch phi tập trung (Decentralized Exchange, DEX) giải quyết vấn đề này bằng cách đưa luật giao dịch vào hợp đồng thông minh trên blockchain. Người dùng tự giữ khóa riêng trong ví và tự ký từng giao dịch, không ai giữ hộ tiền của ai, nên DEX có tính không lưu ký (non-custodial). Khó khăn là nếu làm sàn theo kiểu sổ lệnh trên blockchain thì mỗi lần đặt, sửa, hủy lệnh đều tốn phí gas và phải chờ block, rất chậm và tốn kém.

Nhà tạo lập thị trường tự động (AMM) là cách các DEX như Uniswap vượt qua khó khăn đó [@uniswapv2]. Thay vì ghép người mua với người bán, AMM để người dùng giao dịch trực tiếp với một pool chứa hai token, giá do một công thức tự tính, phổ biến nhất là $x \cdot y = k$. Ai cũng có thể góp vốn vào pool để nhận phí giao dịch. Nhờ đơn giản và minh bạch, AMM trở thành mô hình phổ biến của DEX, và cũng là đề tài mà nhóm thực hiện trong đồ án này.

## Mục tiêu đồ án {#sec:c1-mt}

Mục tiêu của đồ án là xây dựng một DEX đơn giản dựa trên AMM $x \cdot y = k$, theo mô hình Uniswap V2 rút gọn, chạy được trọn vẹn từ hợp đồng tới giao diện. Cụ thể, nhóm đặt ra các mục tiêu sau:

- Viết hợp đồng lõi (pool) và hợp đồng định tuyến (Router) cho ba nghiệp vụ thêm thanh khoản, swap và rút thanh khoản, có kiểm tra thanh khoản và trượt giá.
- Tạo token ERC-20 để giao dịch, LP token được mint, burn theo phần góp vốn, staking LP token để nhận thưởng, và phí giao dịch tự động trả cho LP.
- Xây dựng giao diện web kết nối ví MetaMask, báo giá theo thời gian thực, có bảng điều khiển pool.
- Tích hợp IPFS để lưu danh sách token, biên lai giao dịch lớn đã mã hóa và tài liệu đề xuất quản trị, có kiểm soát quyền ghi và quyền đọc.
- Cho cộng đồng bỏ phiếu đổi phí qua hợp đồng quản trị và Timelock.
- Làm thêm phần nâng cao dựa trên bài báo khoa học: phân tích tấn công sandwich và tổn thất LVR của nhà cung cấp thanh khoản trên chính pool của đồ án.

## Phạm vi {#sec:c1-pv}

Đây là đồ án môn học nên nhóm giới hạn phạm vi khá chặt. Hệ thống chỉ có một pool cho một cặp token thử nghiệm TKA và TKB, không có hợp đồng Factory để tạo nhiều pool. Bản demo chạy trên chuỗi cục bộ Anvil trên laptop để không phụ thuộc mạng Internet, kèm một bản triển khai trên testnet Sepolia làm minh chứng. Toàn bộ token đều là token thử, không có giá trị thật, và hệ thống không phải là một sản phẩm để đưa ra sử dụng thật. Các tham số thời gian của phần quản trị được rút ngắn để chạy được trong buổi demo. Hai phần nghiên cứu nâng cao dừng ở mức tái lập, mô phỏng và đề xuất; riêng phần cảnh báo sandwich đã được đưa vào giao diện.

## Phân công công việc {#sec:c1-pc}

Nhóm có bốn thành viên, mỗi người phụ trách chính một mảng như @tbl:assign; chi tiết hơn nằm ở Phụ lục C.

Table: Phân công công việc {#tbl:assign widths=4.5,8.5}
| Thành viên | Phụ trách chính |
|---|---|
| Phạm Nguyễn Thanh Sơn (nhóm trưởng) | Lõi AMM (pool, Router), triển khai Sepolia, phần nâng cao (sandwich, LVR) |
| Trần Tuấn Minh | Token, staking, quản trị, phân quyền RBAC |
| Võ Thanh Nhàn | Giao diện DApp, kịch bản demo, slide, video |
| Lê Gia Quyền | Backend, IPFS, mã hóa, trang lịch sử, biên tập báo cáo |

## Bố cục báo cáo {#sec:c1-bc2}

Ngoài chương này, báo cáo gồm sáu chương. @sec:c2 tóm tắt lý thuyết nền. @sec:c3 phân tích yêu cầu và trình bày thiết kế, gồm use case, kiến trúc, phân bổ dữ liệu và mô hình phân quyền. @sec:c4 trình bày phần hiện thực từng thành phần. @sec:c5 nói về kiểm thử, triển khai và đối chiếu với yêu cầu đề bài. @sec:c6 là phần nâng cao dựa trên bài báo khoa học. @sec:c7 tổng kết kết quả, hạn chế và hướng phát triển.

# CƠ SỞ LÝ THUYẾT {#sec:c2}

Trước khi đi vào thiết kế, nhóm tóm lược những kiến thức nền được dùng trực tiếp ở các chương sau. Nhóm chỉ giữ phần lý thuyết thật sự cần cho đồ án và nêu chỗ áp dụng trong hệ thống khi cần.

## Blockchain, Ethereum và hợp đồng thông minh {#sec:c2-bc}

Blockchain là một sổ cái được nhiều máy cùng giữ, các giao dịch được gom thành khối, mỗi khối chứa mã băm của khối trước nên sửa một khối cũ sẽ làm hỏng cả chuỗi phía sau. Bitcoin là hệ thống đầu tiên dùng cách này để chuyển tiền trực tiếp giữa hai người mà không cần một bên trung gian được tin cậy [@nakamoto]. Ethereum mở rộng ý tưởng đó: ngoài chuyển tiền, chuỗi còn chạy được chương trình gọi là hợp đồng thông minh (smart contract) [@buterin]. Mỗi hợp đồng có code và trạng thái riêng, được mọi nút thực thi giống hệt nhau trên máy ảo EVM, nên kết quả là như nhau với tất cả mọi người [@wood].

Trên Ethereum có hai loại tài khoản: tài khoản do người dùng giữ bằng khóa riêng, và tài khoản hợp đồng. Người dùng muốn thay đổi trạng thái thì phải gửi một giao dịch có chữ ký bằng khóa riêng của mình và trả phí gas cho phần tính toán. Ngược lại, đọc trạng thái thì không tốn phí. Hợp đồng có thể phát ra sự kiện (event) để các chương trình bên ngoài theo dõi, đây là cách Backend của nhóm biết có giao dịch swap mới. Hợp đồng đã triển khai thì không sửa được code, nên mọi lỗi phải được tìm ra trước khi triển khai, đây là lý do nhóm đầu tư nhiều vào kiểm thử (@sec:c5-test).

Với một sàn giao dịch, điều này dẫn tới tính không lưu ký đã nói ở @sec:c1-bc: tiền nằm trong ví người dùng hoặc trong hợp đồng có luật công khai, và không ai, kể cả người viết hợp đồng, rút được tiền của người khác nếu hợp đồng không có hàm cho phép điều đó.

## Token ERC-20 và các mở rộng {#sec:c2-erc20}

ERC-20 là chuẩn giao diện cho token có thể thay thế lẫn nhau trên Ethereum [@eip20]. Một token ERC-20 là một hợp đồng giữ bảng số dư của mọi địa chỉ, với sáu hàm: `totalSupply`, `balanceOf`, `transfer`, `approve`, `allowance`, `transferFrom`, và hai sự kiện `Transfer`, `Approval`. Cặp `approve`/`transferFrom` cho phép một hợp đồng khác lấy token của người dùng trong giới hạn người dùng đã cho phép, đây là cách mọi DEX lấy token vào pool. Việc tạo thêm token (mint) và hủy token (burn) không nằm trong chuẩn, mỗi token tự quy định ai được làm và khi nào.

Nhóm dùng thêm hai mở rộng. EIP-2612 (Permit) cho phép approve bằng một chữ ký ngoài chuỗi thay vì một giao dịch riêng [@eip2612]. Mở rộng Votes của OpenZeppelin lưu lại số phiếu của mỗi địa chỉ theo từng block, gọi là checkpoint, để hợp đồng quản trị đọc được số phiếu tại một thời điểm trong quá khứ; người giữ token phải ủy quyền (delegate) thì số dư mới được tính thành phiếu [@oz].

## Nhà tạo lập thị trường tự động x·y = k {#sec:c2-amm}

Sàn truyền thống khớp lệnh bằng sổ lệnh: người mua và người bán đặt giá, sàn ghép hai bên lại. Cách này cần nhiều lệnh liên tục và tốn gas nếu làm trên chuỗi. Nhà tạo lập thị trường tự động (Automated Market Maker, AMM) thay sổ lệnh bằng một pool chứa hai token và một công thức định giá. Dạng phổ biến nhất là pool tích hằng số, được Uniswap dùng [@uniswapv2] và được phân tích như một lớp hàm định giá tổng quát trong nghiên cứu của Angeris và Chitra [@angeris].

Gọi x, y là dự trữ hai token trong pool. Pool chỉ chấp nhận một giao dịch nếu sau giao dịch tích $x \cdot y$ không nhỏ hơn $k = x \cdot y$ trước đó. Nếu không có phí, một người đưa vào $\Delta x$ token X sẽ nhận về $\Delta y$ token Y sao cho $(x + \Delta x)(y - \Delta y) = x \cdot y$, tức:

$$\Delta y = \frac{y \cdot \Delta x}{x + \Delta x}$$

Giá tức thời của X tính theo Y là $y/x$. Khi có người mua Y, y giảm và x tăng nên Y đắt lên; pool tự điều chỉnh giá theo cung cầu mà không cần ai đặt giá. Khi có phí f, phần phí được trừ khỏi lượng vào trước khi áp công thức, nhưng toàn bộ lượng vào vẫn nằm lại trong pool, nên k tăng nhẹ sau mỗi giao dịch. Với phí 0,30% của Uniswap V2, lượng vào thực sự tham gia công thức là 99,7% lượng gửi vào.

Từ công thức này có ba khái niệm nhóm dùng nhiều. Trượt giá (slippage) là chênh lệch giữa lượng nhận thực tế và lượng người dùng thấy lúc đặt lệnh, do giá có thể thay đổi trước khi giao dịch được đưa vào block; người dùng tự đặt mức trượt giá tối đa chấp nhận được. Price impact là mức giá xấu đi do chính giao dịch của mình gây ra: giao dịch càng lớn so với pool thì giá thực hiện càng xa giá tức thời. Cuối cùng, LP token là token đại diện cho phần sở hữu của người góp vốn trong pool: góp vốn thì được mint, rút vốn thì bị burn, và vì phí ở lại trong pool nên mỗi LP token đổi được ngày càng nhiều token hơn. Cần lưu ý rằng khi giá thay đổi, người góp vốn có thể nhận lại giá trị thấp hơn so với việc giữ nguyên hai token; phí chỉ bù một phần thiệt hại này, và @sec:c6-lvr phân tích kỹ hơn bằng đại lượng LVR.

## IPFS và định danh theo nội dung {#sec:c2-ipfs}

IPFS (InterPlanetary File System) là hệ thống lưu file ngang hàng, trong đó file được định danh bằng chính nội dung chứ không bằng vị trí [@ipfs]. File được băm thành một mã định danh nội dung gọi là CID. Ai muốn tải file chỉ cần CID, mạng sẽ tìm nút đang giữ file đó. Vì CID tính từ nội dung, đổi một byte thì CID đổi, nên khi so CID nhận được với CID đã biết là kiểm tra được file có bị sửa hay không. Một file chỉ tồn tại trên mạng khi còn ít nhất một nút giữ (ghim, pin) nó, nên các dịch vụ ghim như Pinata thường được dùng để giữ bản sao lâu dài [@ipfsdocs].

IPFS hợp với blockchain vì ghi dữ liệu lớn lên chuỗi rất tốn gas, trong khi một CID chỉ vài chục byte. Cách làm phổ biến là để file trên IPFS và ghi CID lên chuỗi. Có hai điểm cần nhớ: IPFS chỉ lưu trữ chứ không chạy logic, và IPFS công khai, ai có CID đều tải được, nên dữ liệu riêng tư phải được mã hóa trước khi đưa lên. @sec:c3-data trình bày cách nhóm áp dụng hai điểm này.

## Kiểm soát truy cập dựa trên vai trò {#sec:c2-rbac}

Kiểm soát truy cập dựa trên vai trò (Role-Based Access Control, RBAC) được Ferraiolo và Kuhn đề xuất cho các hệ thống nhiều người dùng [@ferraiolo]: thay vì gán quyền trực tiếp cho từng người, quyền được gán cho vai trò, và người dùng được gán vai trò. Sandhu và cộng sự sau đó hệ thống hóa thành một họ mô hình, gồm RBAC cơ bản, RBAC có phân cấp vai trò và RBAC có ràng buộc [@sandhu]. Ưu điểm chính là khi một người đổi công việc, chỉ cần gỡ vai trò cũ và gán vai trò mới, còn khi cần một loại quyền mới thì thêm một vai trò mà không ảnh hưởng các vai trò khác.

Trong hợp đồng thông minh, OpenZeppelin cài RBAC bằng hợp đồng `AccessControl` [@oz]. Mỗi vai trò là một giá trị 32 byte, các hàm cần quyền được đánh dấu chỉ cho vai trò tương ứng gọi, và các hàm `grantRole`, `revokeRole`, `renounceRole` dùng để cấp, thu hồi và tự bỏ vai trò. Mỗi vai trò có một vai trò quản trị riêng, cho phép dựng phân cấp. Mô hình phân quyền cụ thể của đồ án nằm ở @sec:c3-rbac.

## Mã hóa AES-GCM, HKDF và RSA-OAEP {#sec:c2-crypto}

Phần biên lai của đồ án dùng ba kỹ thuật mật mã chuẩn, mỗi kỹ thuật giải quyết một việc. AES là thuật toán mã hóa khối khóa đối xứng do NIST chuẩn hóa [@aes], tức bên mã hóa và bên giải mã dùng chung một khóa; AES-256 dùng khóa 256 bit. GCM (Galois/Counter Mode) là một chế độ dùng AES vừa mã hóa vừa xác thực [@gcm]: ngoài bản mã, nó sinh một thẻ xác thực, nếu bản mã bị sửa dù một bit thì giải mã sẽ báo lỗi. Mỗi lần mã hóa cần một IV (giá trị khởi tạo) 12 byte không được lặp lại với cùng một khóa.

HKDF là hàm dẫn xuất khóa dựa trên HMAC [@hkdf]. Từ một khóa gốc bí mật, HKDF sinh ra các khóa con khác nhau tùy theo hai tham số muối (salt) và thông tin ngữ cảnh (info). Nhờ vậy hệ thống chỉ cần giữ một khóa gốc mà vẫn có một khóa riêng cho mỗi bản ghi, và dựng lại được khóa đó bất cứ lúc nào.

RSA là thuật toán mã hóa khóa bất đối xứng: mã hóa bằng khóa công khai, chỉ người giữ khóa riêng mới giải mã được. OAEP là cách đệm dữ liệu được khuyến nghị khi dùng RSA để mã hóa, trong chuẩn PKCS #1 [@rsa]. RSA chậm và chỉ mã hóa được dữ liệu ngắn, nên trong thực tế người ta không dùng RSA để mã hóa cả nội dung mà chỉ dùng để "bọc" một khóa AES ngắn, còn nội dung thì mã hóa bằng AES. Cách kết hợp ba kỹ thuật này trong đồ án được trình bày ở @sec:c4-sec.

## Chữ ký EIP-191 và đăng nhập bằng ví {#sec:c2-sig}

Ngoài ký giao dịch, ví Ethereum còn ký được một thông điệp văn bản. EIP-191 quy định cách ký này: thông điệp được thêm một tiền tố cố định trước khi băm và ký, để chữ ký trên thông điệp không bao giờ bị dùng lại như chữ ký của một giao dịch [@eip191]. Từ thông điệp và chữ ký, bất kỳ ai cũng khôi phục được địa chỉ đã ký mà không cần biết khóa riêng.

EIP-4361 (Sign-In with Ethereum) dựa trên cách ký này để làm đăng nhập bằng ví [@eip4361]: máy chủ đưa ra một nonce, người dùng ký một thông điệp gồm tên miền, địa chỉ, mạng, nonce và thời hạn, máy chủ kiểm tra chữ ký thay cho mật khẩu. Nonce chỉ dùng một lần và thông điệp gắn với tên miền giúp chống phát lại chữ ký ở nơi khác hoặc lần khác. Đồ án dùng một dạng rút gọn của cách làm này để xác thực người xin khóa biên lai (@sec:c4-sec).

## Quản trị on-chain và Timelock {#sec:c2-gov}

Quản trị on-chain cho phép người giữ token quyết định thay đổi của hệ thống bằng bỏ phiếu ngay trên chuỗi. Bộ hợp đồng Governor của OpenZeppelin cài một quy trình phổ biến [@oz]: người có đủ số phiếu tạo đề xuất gồm các lệnh gọi hợp đồng sẽ được thực hiện; sau một khoảng chờ, việc bỏ phiếu mở trong một khoảng thời gian; đề xuất thành công nếu đạt số phiếu tối thiểu (quorum) và phiếu thuận nhiều hơn phiếu chống. Số phiếu được đọc tại thời điểm chốt nhờ checkpoint của token, nên không thể chuyển token sang ví khác để bỏ phiếu hai lần.

Đề xuất thành công không thực thi ngay mà được xếp hàng vào một hợp đồng Timelock, phải chờ hết một khoảng trễ tối thiểu rồi mới được thực thi. Khoảng trễ này cho người dùng thời gian xem trước thay đổi và rút tiền nếu không đồng ý. Trong đồ án, Timelock là bên duy nhất được đổi phí của pool và mở kỳ thưởng mới (xem @sec:c3-rbac và @sec:c4-staking).

# PHÂN TÍCH VÀ THIẾT KẾ {#sec:c3}

Để đi tới thiết kế, trước hết nhóm phân tích đề tài thành các tác nhân và use case, rồi dựa vào đó dựng kiến trúc, cách phân bổ dữ liệu giữa blockchain, IPFS và máy chủ, các hợp đồng thông minh và mô hình phân quyền. Phần hiện thực chi tiết của từng thành phần được để lại cho @sec:c4.

## Tác nhân của hệ thống {#sec:c3-actor}

Khi đọc đề bài, nhóm thấy hệ thống không chỉ có một loại người dùng. Cùng một người có thể vừa đổi token, vừa góp vốn, vừa bỏ phiếu, nhưng mỗi việc cần quyền và dữ liệu khác nhau, nên nhóm tách thành các tác nhân theo vai trò mà họ đóng trong từng việc. Một ví MetaMask có thể đóng nhiều vai trò cùng lúc, điều này sẽ được nói kỹ hơn ở @sec:c3-rbac. @tbl:actor liệt kê các tác nhân mà nhóm xác định.

Table: Các tác nhân của hệ thống {#tbl:actor widths=4,9}
| Tác nhân | Mô tả |
|---|---|
| Người dùng | Bất kỳ ai có ví: kết nối ví, nhận token thử từ faucet, xem pool, giá và lịch sử |
| Người giao dịch | Hoán đổi token A lấy token B (hoặc ngược lại), có thể ghi chú đối soát cho giao dịch lớn và xem biên lai của chính mình |
| Nhà cung cấp thanh khoản | Gửi cặp token vào pool để nhận LP token, rút thanh khoản, stake LP token để nhận thưởng DEX |
| Người nắm giữ token DEX | Ủy quyền phiếu, tạo đề xuất, bỏ phiếu và thực thi đề xuất đổi phí |
| Kiểm toán viên | Được cấp vai trò kiểm toán để xem mọi biên lai và xuất báo cáo tổng hợp |
| Quản trị viên | Cấp và thu hồi vai trò trên hợp đồng Registry, cập nhật danh sách token |
| Backend (hệ thống) | Tác nhân phần mềm: nghe sự kiện swap, tạo biên lai mã hóa, nhận tài liệu đề xuất, kiểm tra chữ ký |

Người giao dịch và nhà cung cấp thanh khoản đều là trường hợp riêng của người dùng nên kế thừa các use case chung như kết nối ví hay xem pool. Backend được đưa vào như một tác nhân vì nó thật sự gọi hợp đồng và lưu file lên IPFS thay cho người dùng, nên nhóm muốn thể hiện rõ nó làm gì và bị giới hạn quyền ra sao.

## Yêu cầu chức năng và phi chức năng {#sec:c3-req}

Từ đề bài, nhóm gom yêu cầu chức năng thành năm nhóm như trong @tbl:req. Mỗi nhóm sau đó ứng với một hoặc vài hợp đồng và một trang trên giao diện, nên việc chia việc trong nhóm cũng đi theo các nhóm này.

Table: Các nhóm yêu cầu chức năng {#tbl:req widths=3.5,9.5}
| Nhóm yêu cầu | Nội dung chính |
|---|---|
| Lõi AMM | Thêm thanh khoản theo đúng tỉ lệ pool và nhận LP token; hoán đổi theo công thức $x \cdot y = k$ với phí giao dịch (mặc định 0,30%); rút thanh khoản kèm phần phí đã tích lũy; từ chối giao dịch khi pool không đủ thanh khoản, khi trượt giá vượt mức chấp nhận hoặc khi quá hạn chót |
| Giao diện DApp | Kết nối MetaMask; báo giá theo thời gian thực, hiển thị phí, price impact và lượng nhận tối thiểu; bảng điều khiển pool với TVL và phần thưởng dự kiến; đọc lại giá từ hợp đồng ngay trước khi ký |
| Lưu trữ IPFS | Danh sách token và logo trên IPFS; biên lai giao dịch lớn được mã hóa và tự động đưa lên IPFS; tài liệu đề xuất quản trị dạng PDF |
| Phân quyền | Chỉ đúng vai trò mới ghi được con trỏ dữ liệu lên chuỗi; chỉ người giao dịch hoặc kiểm toán viên đọc được biên lai |
| Staking và quản trị | Stake LP token để nhận thưởng DEX; bỏ phiếu đổi mức phí, thực thi qua Timelock, phí không vượt trần 1% |

Bên cạnh chức năng, nhóm đặt ra một số yêu cầu phi chức năng. Quan trọng nhất là tính không lưu ký (non-custodial): không hợp đồng nào có hàm cho quản trị viên rút tài sản của pool hay của người stake, và khóa riêng của người dùng luôn nằm trong ví của họ. Thứ hai là dữ liệu riêng tư trong biên lai phải được mã hóa trước khi đưa lên IPFS, vì IPFS là mạng công khai. Thứ ba là hệ thống phải kiểm thử được bằng test tự động, nhất là tính chất k không giảm sau mỗi lần swap. Cuối cùng, vì demo chạy trên laptop, hệ thống cần chạy ổn định trên chuỗi cục bộ Anvil và có thêm một bản triển khai trên testnet Sepolia để làm minh chứng.

## Sơ đồ use case {#sec:c3-uc}

Nhóm vẽ sơ đồ use case theo chuẩn UML [@uml] và tách thành hai hình cho dễ đọc: một hình cho phần giao dịch và thanh khoản, một hình cho phần quản trị, biên lai và phân quyền. Trong cả hai hình, quan hệ «include» nghĩa là use case gốc bắt buộc phải gọi use case được include, còn «extend» nghĩa là use case mở rộng chỉ xảy ra trong một điều kiện nhất định, use case gốc vẫn chạy được khi không có nó.

Như @fig:uc-gd cho thấy, "Hoán đổi token" và "Thêm thanh khoản" đều include "Cấp quyền chi token (approve)", vì theo chuẩn ERC-20 thì Router chỉ lấy được token của người dùng sau khi người dùng đã approve. Ngược lại, "Kiểm tra rủi ro sandwich", "Nhập ghi chú đối soát" và "Tạo biên lai mã hóa" là các extend của "Hoán đổi token": người dùng có thể bỏ qua cảnh báo hay không nhập ghi chú mà swap vẫn thành công, còn biên lai chỉ được tạo khi lượng vào từ 2% lượng dự trữ của pool trở lên. Use case "Tạo biên lai mã hóa" do Backend thực hiện chứ không phải người giao dịch.

![Sơ đồ use case phần giao dịch và thanh khoản](figs/uc-giao-dich.png){#fig:uc-gd width=15}

@fig:uc-qt là phần còn lại của hệ thống. Người nắm giữ DEX có bốn use case theo đúng vòng đời một đề xuất: ủy quyền phiếu, tạo đề xuất, bỏ phiếu, rồi xếp hàng và thực thi. "Tạo đề xuất" include "Tải tài liệu PDF lên IPFS" vì nhóm muốn mỗi đề xuất đều có tài liệu giải thích đi kèm. Hai use case "Xem biên lai của mình" và "Xem mọi biên lai" đều include "Ký xác thực bằng ví", vì Backend chỉ trả khóa giải mã khi biết chắc người hỏi là ai. Quản trị viên chỉ có hai việc là cấp, thu hồi vai trò và cập nhật danh sách token; nhóm cố tình để quản trị viên không có use case nào liên quan tới tiền trong pool.

![Sơ đồ use case phần quản trị, biên lai và phân quyền](figs/uc-quan-tri.png){#fig:uc-qt width=15}

## Đặc tả use case chính {#sec:c3-spec}

Trong số các use case trên, nhóm chọn bốn use case quan trọng nhất để đặc tả chi tiết, vì chúng đi qua nhiều thành phần và có nhiều luồng lỗi nhất: hoán đổi token, thêm thanh khoản, đổi phí qua quản trị và xem biên lai mã hóa.

@tbl:uc-swap đặc tả use case hoán đổi token. Điểm nhóm chú ý nhất ở đây là giá hiển thị trên giao diện có thể đã cũ khi người dùng bấm ký, nên giao diện phải đọc lại giá và chạy thử giao dịch trước khi gửi.

Table: Đặc tả use case "Hoán đổi token" {#tbl:uc-swap widths=3,10}
| Mục | Nội dung |
|---|---|
| Tác nhân | Người giao dịch (chính); Backend (phụ, khi giao dịch lớn) |
| Tiền điều kiện | Ví đã kết nối đúng mạng; pool đã có thanh khoản; ví có đủ token vào |
| Luồng chính | 1. Người giao dịch chọn chiều swap và nhập lượng token vào.<br>2. DApp đọc báo giá từ Router sau mỗi block, hiển thị lượng nhận, phí, price impact và lượng nhận tối thiểu theo mức trượt giá (mặc định 0,5%).<br>3. Người giao dịch approve đúng số token cần cho Router.<br>4. Khi bấm Swap, DApp đọc lại giá và chạy thử giao dịch, rồi gửi kèm lượng nhận tối thiểu và hạn chót.<br>5. Router kiểm tra hạn chót, tính lượng ra theo $x \cdot y = k$ có phí và hủy giao dịch nếu lượng ra thấp hơn mức tối thiểu; sau đó Router chuyển token của người giao dịch vào pool và gọi `swap`.<br>6. Pool chuyển token ra cho người nhận, kiểm tra lại k có tính phí rồi cập nhật dự trữ; Router phát sự kiện `SwapExecuted`, DApp báo thành công. |
| Luồng phụ | 2a. DApp hỏi Backend xem ở mức trượt giá đang chọn, kẻ tấn công sandwich có thể có lãi hay không; nếu có, DApp hiện cảnh báo và nút dùng mức trượt giá an toàn.<br>2b. Người giao dịch có thể nhập ghi chú đối soát, ghi chú chưa được gửi đi ở bước này.<br>4a. Sau khi có mã giao dịch, DApp gửi ghi chú đã nhập kèm chữ ký lên Backend.<br>6a. Lượng vào từ 2% dự trữ trở lên: Backend tạo biên lai mã hóa (xem @fig:act-swap). |
| Ngoại lệ | Giá đổi quá mức trượt giá giữa bước 2 và 4: DApp yêu cầu xác nhận lại. Quá hạn chót, lượng ra thấp hơn mức tối thiểu, pool rỗng hoặc lượng bằng 0: giao dịch bị hủy, token không bị trừ, người dùng chỉ mất phí gas. |
| Hậu điều kiện | Số dư hai token và dự trữ của pool thay đổi; phí giao dịch (mặc định 0,30%) ở lại trong pool; sự kiện swap được ghi trên chuỗi |

Use case thêm thanh khoản ở @tbl:uc-add đơn giản hơn, nhưng có một điểm cần chú ý: DApp tự điền lượng theo tỉ lệ dự trữ lúc người dùng xem, nhưng tỉ lệ đó vẫn có thể đổi trước khi giao dịch được đưa vào block (do các swap khác), nên Router phải tính lại lượng tối ưu theo dự trữ lúc thực thi.

Table: Đặc tả use case "Thêm thanh khoản" {#tbl:uc-add widths=3,10}
| Mục | Nội dung |
|---|---|
| Tác nhân | Nhà cung cấp thanh khoản |
| Tiền điều kiện | Ví đã kết nối; có đủ cả hai token |
| Luồng chính | 1. Người dùng nhập lượng một token, DApp tự điền lượng token kia theo tỉ lệ dự trữ hiện tại.<br>2. Người dùng approve từng token cho Router.<br>3. Router tính lượng tối ưu theo tỉ lệ pool, chỉ lấy đúng phần cần, chuyển token vào pool.<br>4. Pool mint LP token cho người dùng theo phần đóng góp.<br>5. DApp hiển thị số LP token và phần sở hữu trong pool. |
| Luồng phụ | 3a. Pool còn rỗng: Router lấy đúng lượng người dùng nhập; pool mint $\sqrt{x \cdot y} - 1000$ đơn vị nhỏ nhất của LP cho người nạp và khóa vĩnh viễn 1.000 đơn vị nhỏ nhất (`MINIMUM_LIQUIDITY`, tức $10^{-15}$ LP). |
| Ngoại lệ | Lượng thực lấy thấp hơn mức tối thiểu người dùng chấp nhận, quá hạn chót, hoặc lượng LP tính ra bằng 0: giao dịch bị hủy. |
| Hậu điều kiện | Dự trữ của pool tăng; người dùng nhận LP token, có thể đem stake để nhận thưởng DEX |

@tbl:uc-gov đặc tả việc đổi phí qua quản trị. Đây là use case dài nhất vì nó trải qua nhiều block và nhiều người tham gia, nên trong demo nhóm dùng tham số thời gian ngắn để chạy trọn một vòng.

Table: Đặc tả use case "Đổi phí qua quản trị" {#tbl:uc-gov widths=3,10}
| Mục | Nội dung |
|---|---|
| Tác nhân | Người nắm giữ DEX (người đề xuất, người bỏ phiếu); Backend |
| Tiền điều kiện | Người đề xuất có ít nhất 1.000 DEX phiếu đã ủy quyền; người bỏ phiếu đã ủy quyền trước thời điểm chốt phiếu |
| Luồng chính | 1. Người đề xuất soạn tài liệu PDF, ký và gửi lên Backend.<br>2. Backend kiểm tra số phiếu của người ký, lưu PDF lên IPFS và trả về CID.<br>3. Người đề xuất gửi đề xuất gồm lệnh đổi phí và mô tả chứa CID.<br>4. Sau thời gian chờ (votingDelay), các người nắm giữ bỏ phiếu Thuận, Chống hoặc Trắng.<br>5. Hết thời gian bỏ phiếu, đề xuất đủ quorum 4% và Thuận nhiều hơn Chống thì thành công.<br>6. Một người bất kỳ xếp hàng đề xuất vào Timelock, chờ hết thời gian trễ rồi thực thi; pool cập nhật phí mới. |
| Luồng phụ | 2a. Người ký chưa đủ 1.000 DEX phiếu: Backend từ chối tải lên. |
| Ngoại lệ | Không đủ quorum hoặc phiếu Chống thắng: đề xuất thất bại. Phí mới vượt 1%: lệnh thực thi bị hủy ngay trong pool. |
| Hậu điều kiện | Phí của pool đổi sang giá trị mới (trong demo: từ 0,30% xuống 0,25%); sự kiện đổi phí được ghi trên chuỗi |

Cuối cùng, @tbl:uc-receipt đặc tả việc xem biên lai. Use case này là nơi gặp nhau của ba thứ: phân quyền trên chuỗi, chữ ký ví và mã hóa, nên nhóm phải nghĩ kỹ thứ tự kiểm tra.

Table: Đặc tả use case "Xem biên lai mã hóa" {#tbl:uc-receipt widths=3,10}
| Mục | Nội dung |
|---|---|
| Tác nhân | Người giao dịch (xem biên lai của mình) hoặc kiểm toán viên (xem mọi biên lai); Backend |
| Tiền điều kiện | Giao dịch đã có biên lai trên Registry; ví đã kết nối |
| Luồng chính | 1. Trên trang Lịch sử, người dùng chọn một giao dịch có biên lai.<br>2. DApp đọc CID từ Registry và tải gói mã hóa từ IPFS.<br>3. DApp xin Backend một nonce dùng một lần, có hạn 5 phút.<br>4. Ví ký thông điệp gồm tên miền, mục đích, mạng, mã giao dịch, nonce và hạn.<br>5. Backend khôi phục địa chỉ từ chữ ký, đối chiếu trên chuỗi: người ký là người giao dịch của biên lai hoặc đang có vai trò kiểm toán viên.<br>6. Backend trả khóa giải mã; trình duyệt giải mã và hiển thị biên lai. |
| Luồng phụ | 1a. Kiểm toán viên có khóa RSA riêng có thể giải mã ngoại tuyến, không cần Backend. |
| Ngoại lệ | Chữ ký sai, nonce đã dùng hoặc hết hạn: từ chối (401). Người ký không phải người giao dịch và không có vai trò kiểm toán viên: từ chối (403). |
| Hậu điều kiện | Nonce bị đánh dấu đã dùng; người có quyền đọc được nội dung biên lai, kể cả ghi chú đối soát |

## Sơ đồ hoạt động {#sec:c3-act}

Đặc tả dạng bảng cho biết các bước, nhưng chưa cho thấy bước nào do thành phần nào làm. Vì vậy nhóm vẽ thêm hai sơ đồ hoạt động có làn (swimlane) cho hai luồng phức tạp nhất.

![Sơ đồ hoạt động của một lệnh swap lớn](figs/act-swap-lon.png){#fig:act-swap width=15}

@fig:act-swap đi theo một lệnh swap lớn qua bốn làn: người giao dịch, hợp đồng thông minh, Backend và IPFS. Có hai điểm rẽ nhánh. Điểm thứ nhất nằm trong hợp đồng: nếu quá hạn chót hoặc trượt giá vượt mức thì giao dịch bị hủy ngay. Điểm thứ hai nằm ở Backend: chỉ khi lượng vào từ 2% dự trữ trở lên thì mới tạo biên lai. Nhóm không ghi cả biên lai lên blockchain vì ghi một khối dữ liệu dài như vậy tốn nhiều gas và ai cũng đọc được, nên nội dung biên lai được đưa lên IPFS và trên chuỗi chỉ giữ lại một mã CID ngắn, như phần cuối của hình thể hiện.

@fig:act-gov là vòng đời đề xuất đổi phí với năm làn. Có thể thấy việc đổi phí không đi thẳng từ người đề xuất tới pool mà phải đi qua nhiều lớp kiểm tra: Backend kiểm tra ngưỡng 1.000 DEX trước khi nhận PDF, Governor kiểm tra lại chính ngưỡng đó trên chuỗi khi tạo đề xuất rồi kiểm tra quorum và kết quả phiếu, cuối cùng pool kiểm tra vai trò của người gọi và trần phí 1%. Nhóm nhận thấy cách chia lớp này giúp một lỗi ở lớp trên (ví dụ giao diện cho nhập phí quá cao) vẫn bị chặn ở lớp dưới.

![Sơ đồ hoạt động của vòng đời đề xuất đổi phí](figs/act-governance.png){#fig:act-gov width=15}

## Kiến trúc tổng thể {#sec:c3-arch}

Hệ thống gồm năm khối chính như @fig:arch. Người dùng thao tác qua DApp viết bằng React, ký giao dịch bằng ví MetaMask (hoặc ví trình duyệt tương thích khác). DApp đọc và ghi trực tiếp lên các hợp đồng trên blockchain, không đi qua Backend. Backend viết bằng FastAPI và web3.py chỉ làm những việc cần giữ bí mật hoặc cần chạy nền: nghe sự kiện swap, mã hóa biên lai, đưa file lên IPFS và ghi CID lên chuỗi. IPFS dùng node Kubo chạy trên máy, có bản sao trên Pinata. Kiểm toán viên có thêm một công cụ dòng lệnh để tải và giải mã biên lai bằng khóa RSA của mình.

![Kiến trúc tổng thể của hệ thống](figs/kien-truc.png){#fig:arch width=15 border=0}

Điểm nhóm muốn nhấn mạnh trong @fig:arch là token chỉ nằm trong hợp đồng và trong ví người dùng. Backend không giữ token của ai, ví của Backend chỉ có đúng một quyền là ghi biên lai, nên nếu Backend ngừng chạy thì người dùng vẫn swap, góp vốn và bỏ phiếu bình thường, chỉ mất phần biên lai. Nhóm chọn kiến trúc này vì nó giữ đúng tinh thần phi tập trung của DEX mà vẫn có chỗ cho các việc không thể làm trên chuỗi.

## Lưu gì, chạy gì: on-chain, IPFS và off-chain {#sec:c3-data}

Một câu hỏi nhóm phải trả lời nhiều lần trong lúc thiết kế là mỗi loại dữ liệu nên nằm ở đâu và mỗi phép tính nên chạy ở đâu. @fig:data tóm tắt câu trả lời theo bốn nơi: người dùng (trình duyệt và ví), Backend, blockchain và IPFS.

![Phân bổ dữ liệu và xử lý giữa các thành phần](figs/phan-bo-du-lieu.png){#fig:data width=15}

Nguyên tắc nhóm dùng khá đơn giản. Ghi lên blockchain tốn gas và ai cũng đọc được, nên chỉ những gì cần đồng thuận giữa mọi người mới để on-chain, cộng thêm các con trỏ CID ngắn. File lớn như tài liệu PDF, logo hay biên lai thì để trên IPFS. Còn bí mật như khóa chủ của máy chủ thì không thể để on-chain hay trên IPFS, nên phải nằm off-chain. @tbl:data liệt kê cụ thể từng nơi lưu gì và chạy gì.

Table: Dữ liệu và xử lý ở từng nơi {#tbl:data widths=2.6,5.2,5.2}
| Nơi | Lưu | Chạy |
|---|---|---|
| Blockchain | Số dư và allowance của token; dự trữ, LP token, mức phí của pool; lượng stake và thưởng; phiếu bầu và trạng thái đề xuất; vai trò; CID danh sách token; bảng mã giao dịch → (người giao dịch, CID biên lai) | Swap theo $x \cdot y = k$; mint, burn LP token; kiểm tra trượt giá và hạn chót; kiểm tra quyền; faucet; tính thưởng; bỏ phiếu; Timelock; đổi phí |
| IPFS | Danh sách token (JSON), logo token (SVG), tài liệu đề xuất (PDF), biên lai đã mã hóa (JSON) | Không chạy logic nào; chỉ lưu và định danh nội dung bằng CID |
| Off-chain (Backend) | Nonce đăng nhập, vị trí block đã đọc, khóa chủ của máy chủ, khóa riêng của ví Backend, khóa công khai RSA của kiểm toán viên, ghi chú đối soát tạm thời | Nghe sự kiện swap, mã hóa, đưa file lên IPFS, ghi biên lai, cấp khóa sau khi kiểm quyền on-chain, kiểm tra rủi ro sandwich, nhận PDF đề xuất |
| Off-chain (trình duyệt) | Khóa riêng trong ví MetaMask | Báo giá, gửi giao dịch qua ví, giải mã và hiển thị biên lai |
| Off-chain (máy kiểm toán viên) | Khóa riêng RSA của kiểm toán viên | Giải mã biên lai ngoại tuyến, xuất báo cáo tổng hợp dạng CSV |

Có một điểm dễ hiểu nhầm mà nhóm muốn nói rõ: IPFS chỉ là nơi lưu trữ, nó không chạy được code như hợp đồng thông minh. Vì CID tính từ nội dung (@sec:c2-ipfs), CID ghi trên chuỗi cũng đóng vai trò kiểm tra toàn vẹn. Nhưng IPFS lại công khai, ai có CID đều tải được file. Vì vậy nhóm kiểm soát việc ghi danh sách token và biên lai bằng RBAC (chỉ đúng vai trò mới ghi được CID lên chuỗi), riêng tài liệu đề xuất thì Backend chỉ nhận khi người ký có đủ 1.000 DEX phiếu; còn việc đọc biên lai được kiểm soát bằng mã hóa cộng với kiểm tra quyền on-chain trước khi cấp khóa.

## Thiết kế hợp đồng thông minh {#sec:c3-contract}

Nhóm tự viết phần lõi AMM theo mô hình Uniswap V2 [@uniswapv2] nhưng rút gọn, chỉ có một pool cho một cặp token, và dùng thư viện OpenZeppelin [@oz] cho các phần đã chuẩn hóa như ERC-20, phân quyền và quản trị. Toàn bộ có 7 file nguồn; khi triển khai thì thành 9 hợp đồng vì TestToken được triển khai hai lần (TKA, TKB) và Timelock là hợp đồng có sẵn của OpenZeppelin. @tbl:contracts tóm tắt vai trò của từng hợp đồng.

Table: Các hợp đồng thông minh và vai trò {#tbl:contracts widths=4,9}
| Hợp đồng | Vai trò |
|---|---|
| `TestToken` (TKA, TKB) | Token ERC-20 thử nghiệm, có faucet cho người dùng tự lấy token |
| `AMMPair` | Pool $x \cdot y = k$, giữ dự trữ, đồng thời là LP token "AMM-LP"; phí đổi được nhưng không vượt 1% |
| `AMMRouter` | Lớp người dùng gọi: thêm, rút thanh khoản, swap; kiểm tra trượt giá và hạn chót |
| `DEXToken` (DEX) | Token thưởng và quyền biểu quyết, tổng cung cố định 1.000.000 DEX |
| `StakingRewards` | Stake LP token để nhận DEX theo thời gian |
| `DEXGovernor` + `TimelockController` | Đề xuất → bỏ phiếu → xếp hàng → thực thi |
| `DEXRegistry` | Phân quyền RBAC cho tài nguyên IPFS: CID danh sách token, biên lai |

Quan hệ giữa các hợp đồng được nhóm giữ ở mức tối thiểu. Router gọi Pair; người dùng không cần gọi thẳng Pair, nhưng nếu có gọi thì Pair vẫn an toàn vì nó tự kiểm tra bằng số dư thực. StakingRewards nhận LP token của Pair và trả thưởng bằng DEX. Governor đọc phiếu từ DEXToken và đẩy lệnh đã thông qua sang Timelock; Timelock là người duy nhất được đổi phí của Pair và mở kỳ thưởng mới cho StakingRewards. Registry đứng riêng, không giữ tài sản nào, chỉ lưu con trỏ và vai trò. Nhóm tách Pair và Router giống Uniswap V2 vì Pair chỉ cần lo đúng toán, còn các kiểm tra tiện cho người dùng như trượt giá, hạn chót, tính lượng tối ưu thì để Router lo, nhờ vậy Pair ngắn và dễ kiểm thử hơn.

## Mô hình phân quyền RBAC {#sec:c3-rbac}

### Vì sao chọn RBAC

Khi bắt đầu, cách đơn giản nhất là mỗi hợp đồng có một chủ sở hữu (owner) được làm mọi thứ. Nhưng nhóm thấy hệ thống có nhiều loại quyền khác nhau: ghi danh sách token, ghi biên lai, đọc mọi biên lai, đổi phí, mở kỳ thưởng, và người giữ các quyền này cũng khác nhau. Nếu dùng một owner thì Backend, vốn chỉ cần ghi biên lai, sẽ phải giữ quyền của cả hệ thống. Vì vậy nhóm chọn mô hình kiểm soát truy cập dựa trên vai trò (Role-Based Access Control, RBAC) [@ferraiolo; @sandhu], cài bằng hợp đồng `AccessControl` của OpenZeppelin.

Trong RBAC, quyền không gắn trực tiếp vào tài khoản mà gắn vào vai trò; tài khoản được gán vai trò thì có quyền của vai trò đó. Mỗi vai trò là một giá trị 32 byte, mỗi hàm cần quyền được đánh dấu chỉ cho vai trò tương ứng gọi. @fig:rbac cho thấy ba tầng này trong hệ thống của nhóm.

![Tài khoản, vai trò và quyền trong hệ thống](figs/rbac-vai-tro.png){#fig:rbac width=14}

Đọc @fig:rbac từ trái sang phải: cột đầu là các tài khoản (kể cả hợp đồng Governor và Timelock cũng là tài khoản), cột giữa là vai trò, cột cuối là hàm mà vai trò đó được gọi. Ví dụ ví Backend chỉ có vai trò ghi biên lai (`RECEIPT_ISSUER`), còn vai trò đổi phí (`FEE_SETTER`) chỉ nằm ở Timelock. @tbl:roles liệt kê đầy đủ ai giữ vai trò gì sau khi hệ thống được triển khai và nạp dữ liệu ban đầu.

Table: Người giữ vai trò sau khi triển khai {#tbl:roles widths=3,4.2,2.8,4}
| Hợp đồng | Vai trò | Người giữ | Được làm |
|---|---|---|---|
| TestToken | owner | đã từ bỏ | (mint) |
| AMMPair | DEFAULT_ADMIN, FEE_SETTER | Timelock | đổi phí, trần 1% (100 bps) |
| StakingRewards | DEFAULT_ADMIN, REWARD_DISTRIBUTOR | Timelock | mở kỳ thưởng mới |
| Timelock | PROPOSER, CANCELLER | Governor | xếp hàng, hủy đề xuất |
| Timelock | EXECUTOR | mọi người | thực thi khi hết thời gian chờ |
| DEXRegistry | DEFAULT_ADMIN, TOKEN_LIST_MANAGER | ví quản trị | cấp, thu hồi vai trò; ghi CID danh sách token |
| DEXRegistry | RECEIPT_ISSUER | ví Backend | ghi biên lai (mã giao dịch, người giao dịch, CID) |
| DEXRegistry | AUDITOR | cấp trong demo | xin khóa đọc mọi biên lai |

Ví triển khai cũng chính là "ví quản trị" trong @tbl:roles. Ngay khi triển khai, vai trò quản trị và đổi phí của AMMPair cùng vai trò quản trị của StakingRewards được trao cho Timelock. Sau đó ví này tự bỏ gần hết quyền còn lại: từ bỏ quyền sở hữu (và quyền mint) của TestToken, từ bỏ vai trò quản trị của Timelock, và từ bỏ vai trò mở kỳ thưởng của StakingRewards sau khi đã nạp kỳ thưởng đầu. Các quyền của Pair và StakingRewards nằm ở Timelock, nên muốn đổi phí hay mở kỳ thưởng mới đều phải đi qua bỏ phiếu. Quyền duy nhất ví này còn giữ là quản trị Registry (`DEFAULT_ADMIN` và `TOKEN_LIST_MANAGER`), để trong demo có thể cấp và thu hồi vai trò kiểm toán trong vài giây. Đây là một hạn chế nhóm chấp nhận cho demo; bản thật nên chuyển quyền quản trị Registry cho Timelock.

### Đổi quyền mà không cần triển khai lại {#sec:c3-rbac-change}

Một yêu cầu quan trọng với phân quyền là đổi quyền phải dễ. Trong RBAC, đổi quyền của một tài khoản chỉ là gọi `grantRole` để cấp thêm vai trò hoặc `revokeRole` để thu vai trò, không cần sửa code hay triển khai lại hợp đồng. @fig:rbac-change minh họa đúng kịch bản nhóm chạy trong demo.

![Đổi quyền của một ví bằng cấp và thu hồi vai trò](figs/rbac-doi-quyen.png){#fig:rbac-change width=15}

Như @fig:rbac-change, ban đầu ví kiểm toán chỉ là một người giao dịch bình thường, xin khóa biên lai của người khác thì bị Backend từ chối (403). Quản trị viên gọi `grantRole` cấp vai trò `AUDITOR`, ví này xin lại thì xem được. Sau đó quản trị viên gọi `revokeRole`, ví lại bị từ chối như cũ. Vì Backend đọc vai trò trên chuỗi đúng lúc nhận yêu cầu, việc cấp hay thu hồi có hiệu lực ngay ở yêu cầu kế tiếp.

Lấy một ví dụ quen thuộc ở trường: một người lúc đầu là sinh viên, sau đó học lên cao học, rồi trở thành giảng viên. Với RBAC, người này vẫn giữ nguyên một tài khoản (một ví), quản trị viên chỉ cần cấp thêm vai trò mới và thu lại vai trò cũ khi cần. Dữ liệu cũ gắn với ví, ví dụ các biên lai đã giao dịch trước đó, vẫn còn nguyên vì địa chỉ ví không đổi. Một tài khoản cũng có thể giữ nhiều vai trò cùng lúc, giống một giảng viên vẫn đang theo học một khóa khác. Tuy vậy cần nói rõ giới hạn của cách này: cấp và thu hồi các vai trò đã có thì không cần triển khai lại, nhưng một loại quyền hoàn toàn mới phải được viết vào code của hợp đồng, mà hợp đồng đã triển khai thì không sửa được. Khi đó phải triển khai một phiên bản hợp đồng mới (hoặc dùng mẫu hợp đồng nâng cấp được, điều nhóm không làm trong đồ án), rồi trỏ hệ thống sang hợp đồng mới.

Ngoài ra `AccessControl` còn có một số tính chất nhóm thấy hữu ích. Mỗi vai trò có một "vai trò quản trị" riêng (mặc định là `DEFAULT_ADMIN_ROLE`), nên có thể dựng phân cấp, ví dụ để một vai trò trưởng nhóm kiểm toán tự cấp vai trò kiểm toán cho người khác. Tài khoản có thể tự bỏ vai trò của mình bằng `renounceRole`, đây cũng là cách người triển khai tự từ bỏ quyền sau khi nạp dữ liệu. Mọi lần cấp hay thu hồi đều phát sự kiện `RoleGranted` hoặc `RoleRevoked`, nên ai cũng có thể kiểm tra lại lịch sử phân quyền trên chuỗi.

### Các lớp quyền không phải RBAC

Không phải quyền nào trong hệ thống cũng là RBAC. Quyền tạo đề xuất và bỏ phiếu là quyền theo token: ai có ít nhất 1.000 DEX phiếu thì được đề xuất, và một đề xuất cần quorum 4% tổng cung. Quyền xem biên lai của chính mình là quyền sở hữu: chỉ địa chỉ đã thực hiện giao dịch mới được coi là người giao dịch của biên lai đó. Nhóm giữ các lớp này riêng vì chúng không do quản trị viên quyết định mà đi theo token hoặc theo chính giao dịch.

## Thiết kế dữ liệu IPFS {#sec:c3-ipfs}

Hệ thống lưu bốn loại dữ liệu trên IPFS như trong @tbl:ipfs. Với mỗi loại, nhóm xác định rõ ai được đưa lên, con trỏ trên chuỗi nằm ở đâu và ai được đọc.

Table: Bốn loại dữ liệu lưu trên IPFS {#tbl:ipfs widths=2.8,2.6,3,3.3,2.3}
| Dữ liệu | Định dạng | Ai đưa lên | Con trỏ trên chuỗi | Ai đọc được |
|---|---|---|---|---|
| Danh sách token | JSON theo chuẩn Uniswap Token Lists | Quản trị viên (vai trò TOKEN_LIST_MANAGER) | CID lưu trong Registry | Công khai |
| Logo token | Ảnh SVG | Quản trị viên, cùng lúc với danh sách token | Đường dẫn logo trong danh sách token | Công khai |
| Tài liệu đề xuất | PDF | Người có ít nhất 1.000 DEX phiếu, qua Backend | CID trong mô tả của đề xuất | Công khai |
| Biên lai giao dịch lớn | JSON đã mã hóa | Backend (vai trò RECEIPT_ISSUER), tự động | Registry: mã giao dịch → (người giao dịch, CID) | Người giao dịch và kiểm toán viên |

Danh sách token theo chuẩn Token Lists [@tokenlists] để có thể dùng lại ở các ví hay DApp khác. Tài liệu đề xuất chỉ nhận PDF, Backend kiểm tra bằng mấy byte đầu của file chứ không tin tên file. Biên lai là loại dữ liệu duy nhất cần giữ kín. Nội dung biên lai gồm mã giao dịch, block, thời gian, người giao dịch, token và lượng vào, ra, giá thực hiện, price impact, phí, dự trữ trước và sau, và ghi chú đối soát do người dùng nhập. Hầu hết các số này vốn đã công khai trên chuỗi; phần thật sự cần giữ kín là ghi chú đối soát, vì nó không có trên chuỗi và có thể chứa thông tin như số hóa đơn hay tên đối tác.

Biên lai được đóng thành một gói (envelope) JSON gồm phiên bản, thuật toán, IV, bản mã, khóa đã bọc cho kiểm toán viên và một phần thông tin công khai (mã giao dịch, mạng, thời gian). Cách tạo khóa và mã hóa gói này được trình bày ở @sec:c4-sec.


# HIỆN THỰC HỆ THỐNG {#sec:c4}

Từ thiết kế ở @sec:c3, nhóm lần lượt hiện thực từng phần: công cụ nhóm dùng, các hợp đồng thông minh, Backend, cách lưu và tải dữ liệu trên IPFS, phần bảo mật và mã hóa, và cuối cùng là giao diện. Với hợp đồng, nhóm chỉ trích những đoạn code ngắn nhất cần để giải thích, phần còn lại mô tả bằng lời.

## Công cụ và framework {#sec:c4-tools}

@tbl:tools liệt kê các công cụ chính. Nhóm chọn theo hai tiêu chí: đúng với yêu cầu của đề bài (Solidity, Web3.py, IPFS), và có tài liệu chính thức đủ rõ để cả nhóm tự học được trong thời gian làm đồ án.

Table: Công cụ và framework sử dụng {#tbl:tools widths=3,4.5,6.5}
| Phần | Công cụ | Dùng để |
|---|---|---|
| Hợp đồng | Solidity 0.8.30 [@solidity] | Ngôn ngữ viết hợp đồng thông minh |
| Hợp đồng | Foundry 1.9.0 [@foundry] | forge để biên dịch, test, chạy script triển khai; anvil để chạy chuỗi cục bộ (block 2 giây); cast để gọi lệnh lên chuỗi |
| Hợp đồng | OpenZeppelin Contracts v5.7.0 [@oz] | ERC-20, Permit, Votes, AccessControl, ReentrancyGuard, SafeERC20, Governor, TimelockController |
| Backend | Python 3.12, FastAPI [@fastapi], web3.py [@web3py] | API cho DApp, nghe sự kiện trên chuỗi, gửi giao dịch ghi biên lai |
| Backend | Thư viện cryptography | HKDF, AES-GCM, RSA-OAEP |
| Frontend | React, Vite, wagmi [@wagmi], viem, RainbowKit | Giao diện, kết nối ví, đọc và ghi hợp đồng |
| Lưu trữ | Kubo v0.43.1 [@ipfsdocs], Pinata | Node IPFS chạy trên máy; Pinata giữ một bản sao |
| Testnet | Sepolia [@networks], Alchemy, Etherscan | Triển khai thử, gọi RPC, xác minh mã nguồn |

Ở phía giao diện nhóm dùng viem chứ không dùng Web3.js. Viem là thư viện có vai trò tương đương Web3.js (gọi JSON-RPC, mã hóa ABI, ký giao dịch) và là nền mà wagmi dựa vào, nên dùng cùng wagmi thì gọn hơn. Ở phía Backend thì nhóm dùng web3.py đúng như đề bài gợi ý.

Về framework cho hợp đồng, nhóm dùng Foundry (gồm forge, anvil và cast) cùng thư viện OpenZeppelin. Nhóm chọn Foundry vì test được viết ngay bằng Solidity, có sẵn fuzz test và invariant test, và Anvil khởi động một chuỗi cục bộ rất nhanh, hợp với việc demo trên laptop.

## Token ERC-20 và nghiệp vụ mint, burn {#sec:c4-token}

Hệ thống có ba loại token: TestToken (TKA, TKB) để giao dịch thử, DEXToken để thưởng và bỏ phiếu, và LP token chính là hợp đồng AMMPair. Cả ba đều kế thừa hợp đồng `ERC20` của OpenZeppelin, nên đều có đủ các hàm và sự kiện của chuẩn EIP-20 [@eip20]: `totalSupply`, `balanceOf`, `transfer`, `approve`, `allowance`, `transferFrom`, cùng hai sự kiện `Transfer` và `Approval`. Nhóm không tự viết lại phần chuẩn này mà chỉ thêm phần nghiệp vụ riêng của từng token, vì phần chuẩn đã được kiểm thử và dùng rộng rãi, tự viết lại vừa tốn công vừa dễ sai. @tbl:mint tóm tắt ai được mint, ai được burn và trong điều kiện nào.

Table: Nghiệp vụ mint và burn của các token {#tbl:mint widths=2.6,3.4,4,4}
| Token | Kế thừa | Mint | Burn |
|---|---|---|---|
| TestToken (TKA, TKB) | ERC20, Ownable | Owner mint lúc nạp dữ liệu ban đầu rồi từ bỏ quyền; sau đó chỉ còn faucet: 1.000 token mỗi lần, mỗi ví chờ 24 giờ | Không có |
| DEXToken (DEX) | ERC20, ERC20Permit, ERC20Votes | Mint đúng một lần 1.000.000 DEX trong constructor, không có hàm mint nào khác | Không có |
| LP token (AMM-LP) | ERC20 (trong AMMPair) | Pool mint khi thêm thanh khoản, theo phần đóng góp | Pool burn khi rút thanh khoản, trả lại token theo tỉ lệ |

### DEXToken: tổng cung cố định

DEXToken kết hợp ba hợp đồng của OpenZeppelin. `ERC20Permit` cài chuẩn EIP-2612 [@eip2612], cho phép approve bằng một chữ ký thay vì một giao dịch riêng. `ERC20Votes` lưu lịch sử số phiếu theo từng block (checkpoint) để Governor đọc lại số phiếu tại đúng thời điểm chốt phiếu của đề xuất, nhờ vậy chuyển token sang ví khác sau thời điểm đó cũng không bỏ phiếu thêm được lần nữa. Đoạn code dưới đây là phần chính của hợp đồng:

```solidity
contract DEXToken is ERC20, ERC20Permit, ERC20Votes {
    uint256 public constant TOTAL_SUPPLY = 1_000_000 ether;

    constructor(address recipient)
        ERC20("DEX Token", "DEX") ERC20Permit("DEX Token")
    {
        _mint(recipient, TOTAL_SUPPLY);  // mint duy nhất một lần
    }
    // override _update, nonces (bắt buộc ở OpenZeppelin v5)
}
```

Vì `_mint` chỉ được gọi trong constructor và hợp đồng không có hàm mint công khai nào, tổng cung luôn cố định ở 1.000.000 DEX. Khi nạp dữ liệu ban đầu, nhóm chia 40% (400.000 DEX) vào StakingRewards cho kỳ thưởng 30 ngày, 30% (300.000 DEX) vào Timelock làm quỹ chung. 30% còn lại trên Anvil được chia cho ba ví demo (LP, người giao dịch, cộng đồng), mỗi ví 100.000 DEX; trên Sepolia thì ví triển khai giữ phần này. Một điểm dễ quên là token chưa tự có quyền bỏ phiếu: người giữ phải gọi `delegate` (có thể ủy quyền cho chính mình) thì số dư mới được tính thành phiếu. Trên giao diện, nhóm có một nút riêng để làm bước này.

### TestToken: faucet có giới hạn

TestToken là token thử nghiệm, kế thừa thêm `Ownable` để chỉ owner được gọi `mint`. Owner dùng quyền này để nạp thanh khoản ban đầu, sau đó gọi `renounceOwnership` nên từ đó không ai mint tự do được nữa. Để người dùng có token thử, hợp đồng có hàm `faucet` cho mỗi ví nhận 1.000 token một lần và phải chờ 24 giờ mới được nhận tiếp; gọi sớm hơn thì giao dịch bị từ chối với lỗi `FaucetCooldown`.

Nhóm ghi nhận rằng vì faucet vẫn mở, về lý thuyết ai cũng có thể gom token thử để mua cạn một phía của pool. Đây là đặc tính của môi trường thử nghiệm chứ không phải của DEX, vì trên mạng thật token không thể tự in ra như vậy.

### LP token: mint khi góp vốn, burn khi rút

AMMPair vừa là pool vừa là LP token "AMM-LP". Khi thêm thanh khoản, Router chuyển hai token vào pool rồi gọi `mint`. Pool không tin con số do người gọi đưa vào mà tự tính lượng vừa nhận bằng cách lấy số dư thực trừ đi dự trữ đã ghi:

```solidity
uint256 amount0 = balance0 - r0;  // lượng token0 vừa nạp
uint256 amount1 = balance1 - r1;
uint256 supply = totalSupply();
if (supply == 0) {  // lần nạp đầu tiên
    uint256 root = Math.sqrt(amount0 * amount1);
    if (root <= MINIMUM_LIQUIDITY)
        revert InsufficientLiquidityMinted();
    liquidity = root - MINIMUM_LIQUIDITY;
    _mint(DEAD, MINIMUM_LIQUIDITY);  // khóa 1000 đơn vị nhỏ nhất
} else {
    liquidity = Math.min(amount0 * supply / r0,
                         amount1 * supply / r1);
}
if (liquidity == 0) revert InsufficientLiquidityMinted();
_mint(to, liquidity);
```

Lần nạp đầu, người nạp nhận $\sqrt{x \cdot y} - 1000$ LP, tính theo đơn vị nhỏ nhất của LP (LP có 18 chữ số thập phân như mọi token ERC-20 ở đây), còn 1.000 đơn vị nhỏ nhất (`MINIMUM_LIQUIDITY`, tức $10^{-15}$ LP) được mint vào địa chỉ 0xdead và bị khóa vĩnh viễn. Cách này học từ Uniswap V2 [@uniswapv2] để chống tấn công lạm phát của người nạp đầu: nếu không khóa, người nạp đầu có thể làm giá một LP token lớn tới mức người nạp sau bị làm tròn xuống 0 LP. Nhóm mint vào 0xdead thay vì địa chỉ 0 vì OpenZeppelin v5 không cho mint tới địa chỉ 0. Các lần nạp sau, số LP nhận được là

$$L = \min\left( \frac{\Delta x \cdot S}{x}, \frac{\Delta y \cdot S}{y} \right)$$

với S là tổng cung LP, nên ai nạp lệch tỉ lệ sẽ chỉ được tính theo phía ít hơn; Router đã tính trước lượng tối ưu để tránh trường hợp này.

Khi rút, người dùng approve LP cho Router, Router chuyển LP vào pool rồi gọi `burn`. Pool đốt số LP đó, gọi là L, và trả mỗi loại token theo tỉ lệ L/S nhân với số dư hiện có $b_0$, $b_1$ của pool:

$$\Delta x = \frac{L}{S} \cdot b_0$$

$$\Delta y = \frac{L}{S} \cdot b_1$$

 Vì số dư đã bao gồm phí tích lũy từ các lần swap, người rút nhận lại cả phần phí tương ứng với phần sở hữu của mình. Cả `mint` và `burn` đều có `nonReentrant` để chặn gọi lại giữa chừng.

Ngoài mint và burn, nghiệp vụ token thứ hai mà hệ thống dùng nhiều là cặp `approve`/`transferFrom`. Người dùng approve cho Router đúng số token cần cho giao dịch, rồi Router dùng `safeTransferFrom` của thư viện SafeERC20 để chuyển thẳng từ ví người dùng vào pool. Router không bao giờ giữ token. Giao diện luôn approve đúng số cần chứ không approve vô hạn, để nếu có sự cố thì phần token bị lộ cũng chỉ giới hạn ở lần giao dịch đó.

## Lõi AMM {#sec:c4-amm}

Hàm `swap` của AMMPair dùng mô hình tích hằng số $x \cdot y = k$ đã trình bày ở @sec:c2-amm. Với phí f tính theo phần vạn (bps) và dự trữ trước giao dịch là $r_{\text{vào}}$, $r_{\text{ra}}$, lượng ra của một giao dịch có lượng vào amountIn được tính như sau:

$$\text{amountInWithFee} = \text{amountIn} \times (10000 - f)$$

$$\text{amountOut} = \frac{\text{amountInWithFee} \times r_{\text{ra}}}{r_{\text{vào}} \times 10000 + \text{amountInWithFee}}$$

Mọi phép chia đều làm tròn xuống, nghĩa là phần lẻ luôn có lợi cho pool. Với pool demo 10.000 TKA và 10.000 TKB, phí 0,30% (30 bps), swap 100 TKA nhận được 98,72 TKB, còn swap 1.000 TKA chỉ nhận được 906,61 TKB. Hai con số này cho thấy rõ tác động giá (price impact): lượng vào tăng 10 lần nhưng lượng ra chỉ tăng khoảng 9,2 lần, vì càng rút nhiều TKB thì TKB trong pool càng khan và càng đắt.

Pool không tin lượng ra do Router tính mà tự kiểm tra lại. Sau khi chuyển token ra cho người nhận, pool đo lượng vào thực tế từ số dư rồi kiểm tra bất biến k có tính phí:

```solidity
uint256 b0Adj = balance0 * 10000 - amount0In * f;
uint256 b1Adj = balance1 * 10000 - amount1In * f;
if (b0Adj * b1Adj < r0 * r1 * 10000 ** 2) revert KInvariant();
```

Viết dưới dạng công thức, với $b_0$, $b_1$ là số dư sau giao dịch, $a_0$, $a_1$ là lượng vào và $r_0$, $r_1$ là dự trữ trước giao dịch, pool đòi hỏi:

$$(b_0 \cdot 10000 - a_0 \cdot f)(b_1 \cdot 10000 - a_1 \cdot f) \geq r_0 \cdot r_1 \cdot 10000^2$$

Phép kiểm tra này nói rằng sau khi trừ phần phí ra khỏi lượng vào, tích hai số dư vẫn không được nhỏ hơn k cũ. Vì phí được giữ lại trong pool, k thực tế tăng nhẹ sau mỗi swap, và đó chính là cách LP được trả phí: mỗi LP token đổi được nhiều token hơn trước. Nhờ kế toán theo số dư thực và kiểm tra k như vậy, pool vẫn an toàn kể cả khi có người gọi thẳng `swap` mà không qua Router. Pool còn cộng phí vào hai bộ đếm `feeAccrued0` và `feeAccrued1` để giao diện hiển thị được tổng phí đã thu.

Hàm `swap` còn kiểm tra thêm vài điều kiện: phải có đúng một chiều ra, lượng ra phải nhỏ hơn dự trữ (nếu không thì báo `InsufficientLiquidity`), người nhận không được là chính hai địa chỉ token, và phải có token vào. Theo công thức trên, với $r_{\text{vào}} > 0$ thì lượng ra luôn nhỏ hơn $r_{\text{ra}}$ nên swap qua Router không thể rút cạn pool; kiểm tra `InsufficientLiquidity` vẫn được giữ để phòng trường hợp pool rỗng hoặc có người gọi thẳng `swap` với lượng ra quá lớn.

Mức phí được đổi qua hàm `setFee`, chỉ vai trò `FEE_SETTER` (do Timelock giữ) được gọi, và bị chặn ở `MAX_FEE_BPS = 100`, tức 1%. Nhóm đặt trần cứng trong code vì nếu chỉ dựa vào bỏ phiếu thì một nhóm nắm nhiều phiếu vẫn có thể đẩy phí lên rất cao.

## Router {#sec:c4-router}

AMMRouter là lớp mà DApp gọi, với ba hàm ghi `addLiquidity`, `swapTokens`, `removeLiquidity` và hai hàm đọc `getAmountOut`, `quote` để báo giá. Router không giữ tiền và không có trạng thái riêng ngoài địa chỉ pool, mọi kiểm tra tiện cho người dùng được đặt ở đây. @tbl:router liệt kê các ràng buộc.

Table: Các ràng buộc của Router {#tbl:router widths=3.5,4,5.5}
| Ràng buộc | Hàm | Lỗi trả về |
|---|---|---|
| Hạn chót | Mọi hàm ghi | `Expired` nếu thời gian block lớn hơn hạn chót |
| Trượt giá khi swap | `swapTokens` | `InsufficientOutput` nếu lượng ra nhỏ hơn mức tối thiểu |
| Trượt giá khi thêm, rút | `addLiquidity`, `removeLiquidity` | `InsufficientAAmount`, `InsufficientBAmount` |
| Đủ thanh khoản | `getAmountOut`, `quote` | `InsufficientLiquidity` khi dự trữ bằng 0 |
| Số lượng hợp lệ | Mọi hàm ghi | `ZeroAmount` |
| Token hợp lệ | `swapTokens` | `InvalidToken` nếu token vào không thuộc pool |

Hàm `swapTokens` tính lượng ra, so với `amountOutMin` người dùng gửi lên, chuyển token vào pool rồi gọi `swap`. Sau đó Router phát sự kiện `SwapExecuted` gồm người giao dịch, token vào, ra, lượng vào, ra, phí và dự trữ trước giao dịch. Nhóm thêm sự kiện này vì sự kiện `Swap` của pool chỉ ghi người gọi là Router chứ không ghi người dùng thật, mà Backend và trang Lịch sử lại cần biết ai giao dịch và dự trữ trước đó là bao nhiêu để xét giao dịch lớn. Hàm `addLiquidity` dùng hàm `quote` để tính lượng tối ưu theo tỉ lệ dự trữ hiện tại: nếu người dùng nhập dư một phía thì Router chỉ lấy đúng phần cần, phần dư vẫn nằm trong ví.

Ở phía DApp, hạn chót được đặt bằng thời gian của block mới nhất cộng 20 phút chứ không dùng đồng hồ máy tính, vì trên chuỗi cục bộ thời gian có thể bị tua nhanh khi demo. Mức trượt giá mặc định là 0,5%, người dùng chọn được 0,1%, 0,5%, 1% hoặc tự nhập.

## Staking {#sec:c4-staking}

StakingRewards theo cách tính thưởng tích lũy phổ biến trong các hợp đồng staking: người dùng stake LP token và nhận DEX theo thời gian, tỉ lệ với phần stake của mình trong tổng số đang stake. Thay vì cộng thưởng cho từng người ở mỗi block (rất tốn gas), hợp đồng giữ một biến tích lũy "thưởng trên mỗi LP" và chỉ cập nhật khi có người stake, rút hoặc nhận thưởng. Thưởng của một người bằng số LP đang stake nhân với phần chênh của biến tích lũy kể từ lần cập nhật trước của người đó.

Kỳ thưởng đầu tiên có 400.000 DEX trong 30 ngày, tức khoảng 13.333 DEX mỗi ngày chia cho mọi người đang stake. Hàm `notifyRewardAmount` mở kỳ mới chỉ do vai trò `REWARD_DISTRIBUTOR` gọi được (sau khi triển khai chỉ còn Timelock giữ), chỉ gọi khi kỳ cũ đã kết thúc, và hợp đồng phải đang giữ đủ DEX cho cả kỳ. Người dùng có các hàm `stake`, `withdraw`, `getReward` và `exit` (rút hết và nhận thưởng một lần), tất cả đều có `nonReentrant`. Hợp đồng không có hàm nào cho quản trị viên rút LP hay DEX ra.

Nhóm có một hạn chế đã biết và chấp nhận: trong khoảng thời gian không có ai stake, phần thưởng của khoảng đó không được trả cho ai và cũng không dùng lại được cho kỳ sau. Vì DEX chỉ là token thử nghiệm, nhóm giữ thiết kế đơn giản và ghi điểm này vào phần hạn chế.

## Quản trị {#sec:c4-gov}

Hợp đồng DEXGovernor được sinh bằng OpenZeppelin Contracts Wizard với các mô-đun đếm phiếu đơn giản (Thuận, Chống, Trắng), đọc phiếu từ DEXToken, quorum theo tỉ lệ tổng cung và điều khiển qua Timelock. Thay đổi duy nhất của nhóm là truyền ba tham số thời gian và ngưỡng đề xuất qua constructor, vì chuỗi cục bộ và Sepolia cần giá trị khác nhau như trong @tbl:govparams. Phiếu được tính theo số block vì DEXToken dùng số block làm đồng hồ.

Table: Tham số quản trị trên hai môi trường {#tbl:govparams widths=5,4,4}
| Tham số | Anvil (block 2 giây) | Sepolia |
|---|---|---|
| Thời gian chờ trước khi bỏ phiếu (votingDelay) | 1 block | 1 block |
| Thời gian bỏ phiếu (votingPeriod) | 30 block | 25 block |
| Ngưỡng tạo đề xuất | 1.000 DEX | 1.000 DEX |
| Quorum | 4% tổng cung | 4% tổng cung |
| Thời gian trễ của Timelock | 60 giây | 120 giây |

Các thời gian này rất ngắn so với thực tế và chỉ mang tính minh họa, để trong buổi demo có thể chạy trọn một vòng đề xuất trong vài phút. Mô tả của đề xuất có dạng một tiêu đề kèm đường dẫn `ipfs://` tới tài liệu PDF. Khi xếp hàng và thực thi, Governor cần đúng chuỗi mô tả gốc: nó băm chuỗi này để tính lại mã đề xuất, rồi dùng mã băm đó làm salt khi chuyển lệnh sang Timelock. Vì vậy DApp lấy chuỗi này từ sự kiện tạo đề xuất chứ không tự dựng lại. Trong demo, nhóm chạy một đề xuất đổi phí từ 0,30% xuống 0,25% qua đủ các bước tạo, bỏ phiếu, xếp hàng và thực thi.

## Registry {#sec:c4-registry}

DEXRegistry là hợp đồng ngắn nhất nhưng là chỗ kiểm soát quyền ghi dữ liệu IPFS. Hàm `setTokenList` chỉ cho `TOKEN_LIST_MANAGER` ghi CID danh sách token mới, mỗi lần ghi tăng số phiên bản và phát sự kiện. Hàm `attachReceipt` chỉ cho `RECEIPT_ISSUER` ghi một biên lai gồm mã giao dịch, người giao dịch và CID; CID không được rỗng và mỗi mã giao dịch chỉ được ghi một lần (`ReceiptExists`), nên biên lai đã ghi không thể bị ghi đè. Hai hàm đọc `getReceipt` và `receiptsOf` cho phép tra biên lai theo mã giao dịch hoặc theo người giao dịch. Nếu một giao dịch chưa có biên lai, `getReceipt` trả về CID rỗng chứ không báo lỗi, để DApp dễ hiển thị "chưa có biên lai".

## Backend {#sec:c4-backend}

Backend là một ứng dụng FastAPI chạy cùng với chuỗi và node IPFS. Nó gồm một bộ nghe sự kiện chạy nền và một số API cho DApp, như trong @tbl:backend.

Table: Các thành phần của Backend {#tbl:backend widths=3.8,9.2}
| Thành phần | Việc |
|---|---|
| Bộ nghe sự kiện | Cứ 2 giây đọc các sự kiện `SwapExecuted` mới, chờ 1 block xác nhận, lọc giao dịch lớn rồi tạo biên lai; lưu vị trí block đã đọc để khởi động lại không bị sót |
| Hàng đợi giao dịch | Gửi các giao dịch `attachReceipt` lần lượt từng cái một để không bị trùng nonce của ví Backend |
| Cấp nonce | Cấp nonce dùng một lần, hạn 5 phút, cho bước ký xác thực |
| Nhận ghi chú | Nhận ghi chú đối soát kèm chữ ký; chỉ nhận nếu người ký đúng là người gửi giao dịch |
| Cấp khóa biên lai | Kiểm chữ ký và quyền trên chuỗi rồi trả khóa giải mã |
| Nhận tài liệu đề xuất | Nhận file PDF tối đa 5 MiB từ ví có đủ 1.000 DEX phiếu, đưa lên IPFS, trả CID |
| Kiểm tra sandwich | Tính lợi nhuận tối đa của kẻ tấn công sandwich và mức trượt giá an toàn (@sec:c6-sw) |
| Kiểm tra sức khỏe | Báo trạng thái kết nối RPC, IPFS và số dư ví Backend |

Một giao dịch được coi là lớn khi lượng vào từ 2% dự trữ phía vào trở lên. Với pool 10.000/10.000, swap 500 TKA (5%) sẽ có biên lai, còn swap 50 TKA (0,5%) thì không. Khi gặp giao dịch lớn, bộ nghe chờ ghi chú đối soát tối đa 10 giây (vì người dùng gửi ghi chú sau khi có mã giao dịch), rồi tạo biên lai, mã hóa, đưa lên IPFS và đẩy lệnh `attachReceipt` vào hàng đợi. Ghi chú chỉ được xóa và vị trí block chỉ được lưu sau khi biên lai đã được xác nhận trên chuỗi, nên nếu gửi lỗi thì lượt đọc sau sẽ xử lý lại block đó; Registry chặn ghi trùng nên làm lại cũng không sinh biên lai đôi.

## Lưu và tải dữ liệu IPFS {#sec:c4-ipfs}

Backend đưa file lên node Kubo chạy trên máy qua API HTTP của Kubo, nhận về CID phiên bản 1, rồi gửi thêm yêu cầu ghim (pin) bản sao lên Pinata. Bước Pinata không chặn luồng chính: nếu lỗi thì biên lai vẫn được ghi, chỉ thiếu bản sao. Nhóm chọn node cục bộ làm đường chính để buổi demo không phụ thuộc vào mạng Internet, còn Pinata giúp file vẫn mở được khi máy của nhóm đã tắt.

Có ba đường đưa dữ liệu lên. Danh sách token và logo do quản trị viên đưa lên bằng một script quản trị, script này tải logo SVG lên trước, ghi CID logo vào danh sách token, tải danh sách lên rồi gọi `setTokenList` trên Registry. Tài liệu đề xuất do người đề xuất gửi qua Backend như đã mô tả. Biên lai thì Backend tự động đưa lên.

Ở chiều tải về, DApp đọc CID từ chuỗi (CID danh sách token từ Registry, CID tài liệu từ mô tả đề xuất, CID biên lai từ `getReceipt`), rồi tải file qua gateway HTTP của IPFS. Nhóm không dùng đường dẫn `ipfs://` làm link bấm được vì trình duyệt thông thường không mở được, nên `ipfs://` chỉ dùng làm định danh bên trong JSON. Kiểm toán viên có thêm một công cụ dòng lệnh riêng để tải và giải mã biên lai, kể cả xuất một báo cáo CSV tổng hợp mọi biên lai.

## Bảo mật và mã hóa {#sec:c4-sec}

### Mã hóa biên lai

Biên lai được mã hóa bằng cách kết hợp ba kỹ thuật ở @sec:c2-crypto, như @fig:crypto. Mỗi biên lai có một khóa riêng K dài 32 byte, được dựng bằng HKDF-SHA256 [@hkdf] từ khóa chủ của máy chủ, với muối (salt) là mã giao dịch và thông tin "receipt-v1". Nội dung biên lai được mã hóa bằng AES-256-GCM [@aes; @gcm] với IV ngẫu nhiên 12 byte. Khóa K sau đó được bọc bằng RSA-OAEP-SHA256 [@rsa] với khóa công khai 3072 bit của kiểm toán viên. Gói kết quả gồm phiên bản, thuật toán, IV, bản mã, khóa đã bọc và một phần thông tin công khai, được đưa lên IPFS, và CID của nó được ghi lên Registry.

![Luồng khóa và mã hóa biên lai](figs/ma-hoa-bien-lai.png){#fig:crypto width=10}

@fig:crypto cho thấy có hai cách mở một biên lai. Cách thứ nhất là qua web: người giao dịch hoặc kiểm toán viên ký xác thực, Backend kiểm tra quyền trên chuỗi rồi trả K, và trình duyệt giải mã bằng Web Crypto. Cách thứ hai dành riêng cho kiểm toán viên: dùng khóa RSA riêng để mở phần khóa đã bọc rồi giải mã, không cần Backend đang chạy. Nhóm dùng HKDF để không phải lưu từng khóa K: chỉ cần khóa chủ và mã giao dịch là dựng lại được K bất cứ lúc nào. Nhóm chọn AES-GCM vì ngoài giữ bí mật, nó còn phát hiện được khi bản mã bị sửa.

### Khóa nào, nằm ở đâu, ai giữ

@tbl:keys liệt kê tất cả các khóa bí mật trong hệ thống và nơi chúng nằm. Nguyên tắc chung là không khóa bí mật nào được đưa lên chuỗi, lên IPFS hay vào kho mã nguồn.

Table: Các khóa trong hệ thống {#tbl:keys widths=3.6,5.4,4}
| Khóa | Nằm ở đâu | Ai giữ, dùng để |
|---|---|---|
| Khóa chủ của máy chủ (32 byte ngẫu nhiên) | Cấu hình bí mật của máy chủ, không đưa vào kho mã nguồn | Backend, để dựng khóa K của từng biên lai |
| Khóa riêng của ví Backend | Cấu hình bí mật của máy chủ | Backend, chỉ có vai trò ghi biên lai |
| Khóa riêng RSA của kiểm toán viên | File PKCS#8 trên máy kiểm toán viên, chỉ chủ file được đọc, có thể đặt passphrase | Kiểm toán viên; không bao giờ đưa lên trình duyệt hay máy chủ |
| Khóa công khai RSA của kiểm toán viên | File công khai, máy chủ đọc lúc khởi động | Backend, để bọc khóa K |
| Khóa riêng ví người dùng | Trong ví MetaMask | Người dùng; hệ thống không bao giờ thấy |
| Khóa ví triển khai trên Sepolia | Không đưa vào kho mã nguồn | Chỉ nhóm trưởng giữ |

Khóa công khai cũng cần được quản lý. Khóa công khai RSA của kiểm toán viên là một file mà Backend đọc khi khởi động; nếu ai đó tráo file này, các biên lai mới sẽ được bọc cho khóa của kẻ tráo. Vì vậy file này nên được bảo vệ như cấu hình: không cho ghi, và đối chiếu dấu vân tay (fingerprint) của khóa khi khởi động. Khi cần thay khóa, kiểm toán viên sinh cặp khóa mới và Backend được trỏ sang khóa công khai mới; các biên lai cũ vẫn chỉ mở được bằng khóa cũ. Với ví người dùng, hệ thống không lưu khóa công khai nào: Backend khôi phục địa chỉ người ký từ chữ ký EIP-191 (khôi phục ECDSA) rồi đối chiếu địa chỉ đó trên chuỗi.

### Xác thực bằng chữ ký ví

Để biết ai đang xin khóa, nhóm dùng chữ ký theo chuẩn EIP-191 [@eip191], cách làm gần giống bản rút gọn của Sign-In with Ethereum [@eip4361]. DApp xin Backend một nonce, ví ký một thông điệp gồm tên miền, mục đích, mạng, mã giao dịch (hoặc mã băm của file PDF), nonce và hạn. Backend không đọc thông điệp do DApp gửi mà tự dựng lại thông điệp từ các trường, rồi khôi phục địa chỉ người ký từ chữ ký. Backend kiểm tra theo thứ tự: tên miền hợp lệ, nonce có tồn tại, chưa dùng, chưa hết hạn, rồi đánh dấu nonce đã dùng trước khi kiểm tra quyền, nên một yêu cầu bị từ chối vì thiếu quyền cũng làm mất nonce. Sai ở bước xác thực trả lỗi 401, không đủ quyền trả 403. Quyền được đọc trên chuỗi ngay lúc nhận yêu cầu, nên cấp hay thu hồi vai trò kiểm toán có hiệu lực ngay.

### Bảo mật hợp đồng

Ở phía hợp đồng, nhóm áp dụng một số biện pháp quen thuộc. Pool và StakingRewards dùng `ReentrancyGuard`. Các hàm `mint`, `burn` của pool và các hàm của StakingRewards tuân theo thứ tự kiểm tra, cập nhật trạng thái rồi mới gọi ra ngoài (checks-effects-interactions). Riêng `swap` theo cách chuyển trước của Uniswap V2: pool chuyển token ra trước rồi mới kiểm tra k và cập nhật dự trữ; hàm này được bảo vệ bằng `nonReentrant`, và nếu kiểm tra k thất bại thì toàn bộ giao dịch bị hủy. Mọi lần chuyển token dùng SafeERC20. Pool có `MINIMUM_LIQUIDITY` chống tấn công của người nạp đầu và kiểm tra k có tính phí. Phí bị chặn ở 1% và chỉ đổi được qua Timelock; thời gian trễ của Timelock (60 giây trên Anvil, 120 giây trên Sepolia) ở đây chỉ mang tính minh họa, bản thật cần lâu hơn nhiều để người dùng kịp phản ứng. Không hợp đồng nào có hàm cho quản trị viên rút tiền, nên hệ thống không lưu ký tài sản của ai. Trượt giá và hạn chót giúp giảm thiệt hại của tấn công sandwich nhưng không loại bỏ hoàn toàn, phần này được phân tích kỹ ở @sec:c6.

### Các trường hợp biên và giới hạn

Trong lúc thiết kế, nhóm tự đặt câu hỏi "nếu chuyện này xảy ra thì sao" cho từng khóa và từng quyền. @tbl:edge tóm tắt các trường hợp nhóm đã xét. Phần lớn là giới hạn nhóm chấp nhận trong phạm vi đồ án, kèm hướng cải thiện nếu làm tiếp.

Table: Các trường hợp biên của phần mã hóa và phân quyền {#tbl:edge widths=4,9}
| Tình huống | Điều xảy ra và hướng xử lý |
|---|---|
| Thu hồi vai trò kiểm toán | Chặn được đường xin khóa qua web, nhưng người đã giữ khóa RSA riêng vẫn mở được các gói cũ vì IPFS công khai. Cách xử lý là thay cặp khóa kiểm toán, biên lai mới dùng khóa mới. Hiện mọi kiểm toán viên dùng chung một cặp khóa |
| Máy chủ biết mọi khóa K | Đây là mô hình quản lý khóa có lưu ký, chưa phải mã hóa đầu-cuối. Lộ khóa chủ thì lộ mọi ghi chú; mất khóa chủ thì người giao dịch không mở được nữa, nhưng kiểm toán viên vẫn mở được nhờ bản bọc RSA |
| Lộ khóa ví Backend | Kẻ xấu có thể gắn biên lai giả hoặc chiếm chỗ biên lai thật (vì không ghi đè được), nhưng không đụng được tiền của người dùng; quản trị viên thu hồi vai trò ghi biên lai |
| Phát lại chữ ký | Bị chặn nhờ nonce dùng một lần, có hạn, và thông điệp gắn với tên miền, mạng và mã giao dịch |
| Sửa gói đã mã hóa | AES-GCM phát hiện bản mã bị sửa; sửa nội dung thì CID cũng đổi và không khớp CID trên chuỗi |
| Khóa K đi qua HTTP | Trên máy cục bộ thì chấp nhận được; triển khai thật cần TLS |
| Số liệu swap vốn công khai | Mã hóa chủ yếu bảo vệ ghi chú đối soát và tài liệu tổng hợp, không che được số liệu đã có trên chuỗi |

## Giao diện {#sec:c4-ui}

DApp có bốn trang dùng chung một thanh trên cùng gồm nút kết nối ví, cảnh báo sai mạng và nút faucet để lấy TKA, TKB thử. @fig:ui-swap là trang Swap trong trường hợp người dùng nhập 500 TKA với trượt giá 0,5%.

![Trang Swap với cảnh báo rủi ro sandwich](../report-assets/screens/b2-sandwich-warning.png){#fig:ui-swap width=15}

Ở @fig:ui-swap, bên trái là ô nhập lượng và ô ghi chú đối soát, kèm dòng báo rằng giao dịch này đủ lớn để có biên lai. Bên phải là phần chi tiết báo giá: tỉ giá, price impact (4,75%), phí 0,3% và lượng nhận tối thiểu. Ô màu vàng là cảnh báo sandwich, cho biết ở mức trượt giá này kẻ tấn công có thể lãi bao nhiêu và có nút để chuyển sang mức trượt giá an toàn. Phần này được giải thích ở @sec:c6-sw. Khi người dùng bấm Swap, DApp đọc lại báo giá ở block mới nhất và chạy thử giao dịch; nếu giá đã đổi vượt mức trượt giá, DApp hiện cả báo giá cũ và mới để người dùng xác nhận lại trước khi ký.

Trang Pool có ba phần: thêm, rút thanh khoản; bảng điều khiển; và farm (stake LP để nhận thưởng DEX). @fig:ui-pool là bảng điều khiển sau một lần swap 500 TKA. Bên trái là dự trữ, giá hai chiều, TVL (tính theo TKB vì token thử không có giá USD), k, $\sqrt{k}$ trên mỗi LP, mức phí và tổng phí đã thu. Bên phải là bảng so sánh trước và sau lần swap gần nhất: k tăng từ 100.000.000 lên 100.014.287,76 và $\sqrt{k}$ trên mỗi LP tăng từ 1 lên khoảng 1,0000714. Nhóm thêm bảng này để cho thấy trực quan rằng phí thật sự ở lại trong pool và làm mỗi LP token có giá trị hơn.

![Bảng điều khiển pool](../report-assets/screens/b3-pool-dashboard.png){#fig:ui-pool width=14}

@fig:ui-farm là phần farm, hiển thị số LP đang stake, DEX đã kiếm được, DEX ước tính mỗi ngày và thời gian còn lại của kỳ thưởng. Ở đây chỉ có một người stake nên người này nhận toàn bộ khoảng 13.333 DEX mỗi ngày của kỳ thưởng.

![Phần farm: stake LP và nhận thưởng DEX](../report-assets/screens/b3-farm-claim.png){#fig:ui-farm width=14}

Trang Lịch sử liệt kê các swap của ví đang kết nối, với giao dịch có biên lai thì có link tới file gốc trên IPFS và nút "Xem phiếu" để xem biên lai. @fig:ui-receipt là một biên lai sau khi người giao dịch đã ký và giải mã: ghi chú đối soát nằm ở trên cùng, bên dưới là các trường như mã giao dịch, block, lượng vào, ra, giá thực hiện, price impact, phí, dự trữ trước và sau, CID và vai trò mà người xem dùng để mở (ở đây là người giao dịch).

![Biên lai đã giải mã trên trang Lịch sử](../report-assets/screens/b4-receipt.png){#fig:ui-receipt width=10}

Trang Lịch sử còn có chế độ kiểm toán: nhập một mã giao dịch bất kỳ để xin xem biên lai. @fig:ui-denied là lúc một ví chưa có vai trò kiểm toán thử xem biên lai của người khác và bị từ chối với thông báo ví này không có quyền AUDITOR. Sau khi quản trị viên cấp vai trò `AUDITOR` cho ví đó, cùng ví này xin lại thì xem được biên lai, như @fig:ui-granted.

![Ví không có vai trò kiểm toán bị từ chối](../report-assets/screens/b5-auditor-denied.png){#fig:ui-denied width=14}

![Cùng ví sau khi được cấp vai trò kiểm toán](../report-assets/screens/b5-auditor-granted.png){#fig:ui-granted width=10}

Ở @fig:ui-granted, dòng cuối của biên lai ghi "Xem với vai trò: auditor", tức Backend đã cấp khóa vì ví có vai trò kiểm toán chứ không phải vì ví là người giao dịch. Đặt hai hình cạnh nhau cho thấy quyền của một ví đổi được ngay chỉ bằng một lần cấp vai trò trên chuỗi, không cần sửa code hay triển khai lại, đúng như kịch bản ở @fig:rbac-change.

Cuối cùng, trang Governance cho phép kích hoạt quyền biểu quyết, tạo đề xuất kèm PDF, bỏ phiếu và có nút xếp hàng, thực thi. @fig:ui-gov là đề xuất "Giảm phí xuống 0,25%" sau khi đã chạy hết vòng: trạng thái Executed, có link tới tài liệu PDF trên IPFS, và kết quả phiếu. Sau đó, khi quay lại trang Swap, dòng phí đã hiển thị 0,25%.

![Đề xuất đổi phí đã được thực thi](../report-assets/screens/b6-governance-executed.png){#fig:ui-gov width=14}

# KIỂM THỬ VÀ TRIỂN KHAI {#sec:c5}

Sau phần hiện thực, nhóm kiểm chứng hệ thống theo bốn hướng: kiểm thử tự động, triển khai lên testnet Sepolia, chạy kịch bản demo, và đối chiếu từng yêu cầu của đề bài với chức năng đã làm.

## Chiến lược kiểm thử {#sec:c5-test}

Vì hợp đồng thông minh sau khi triển khai thì không sửa được, nhóm dồn phần lớn công sức kiểm thử vào hợp đồng, viết bằng Foundry ngay trong Solidity. Nhóm dùng bốn loại test như @tbl:tests, đi từ kiểm tra từng hàm riêng lẻ tới kiểm tra cả một vòng nghiệp vụ.

Table: Các loại test của hợp đồng {#tbl:tests widths=3,10}
| Loại test | Nội dung |
|---|---|
| Unit test | Kiểm tra từng hàm của từng hợp đồng, cả trường hợp thành công lẫn từng lỗi: hết hạn, trượt giá, pool rỗng, lượng bằng 0, sai vai trò, faucet chưa hết thời gian chờ, biên lai trùng |
| Fuzz test | Foundry tự sinh ngẫu nhiên dự trữ và lượng vào: báo giá của Router phải khớp với lượng thực nhận và với công thức; thêm rồi rút ngay thanh khoản chỉ được mất phần làm tròn |
| Invariant test | Foundry gọi ngẫu nhiên chuỗi thao tác (thêm, rút, swap) và kiểm tra sau mỗi bước: dự trữ không vượt số dư, k không giảm qua swap, mỗi swap đều trả phí, giá trị mỗi LP không giảm, Router không giữ token, 1.000 đơn vị nhỏ nhất của LP bị khóa vĩnh viễn vẫn còn |
| Kiểm thử đầu-cuối quản trị | Chạy trọn vòng đề xuất đổi phí trên chuỗi giả lập; kèm các trường hợp thất bại: không đủ quorum, phiếu Chống thắng, phí vượt trần, thực thi khi chưa xếp hàng hoặc chưa hết thời gian trễ, đề xuất khi chưa đủ ngưỡng, gọi thẳng đổi phí mà không qua Timelock |

Ngoài bốn loại trên, nhóm viết thêm một nhóm test bảo mật: thử gọi lại (reentrancy) vào swap, burn của pool và vào StakingRewards bằng một token độc hại, thử tấn công lạm phát của người nạp đầu để kiểm chứng rằng kẻ tấn công không có lãi, và kiểm tra rằng phiếu nhận được sau thời điểm chốt thì không được tính.

Kết quả, toàn bộ 141 test Foundry đều đạt, độ phủ dòng mã của các hợp đồng là 97,9%. Phía Backend có 49 test pytest đều đạt, bao gồm kiểm tra mã hóa và giải mã, xác thực chữ ký và nonce, bộ nghe sự kiện, công cụ kiểm toán và mô hình sandwich. Trong đó có một test chạy chéo giữa Python và mã giải mã của trình duyệt, để chắc rằng gói do Backend mã hóa thì trình duyệt giải mã được.

Nhóm cài GitHub Actions để mỗi khi cập nhật mã nguồn lên kho chung, hệ thống tự làm ba việc: biên dịch hợp đồng và chạy test Foundry kèm báo cáo độ phủ; chạy pytest cho Backend; kiểm tra quy tắc viết mã và đóng gói giao diện. Nhờ vậy, khi bốn thành viên làm song song, lỗi do code của người này làm hỏng phần của người khác được phát hiện trước khi gộp vào bản chung.

## Triển khai trên Sepolia {#sec:c5-sepolia}

Bản demo chính chạy trên chuỗi cục bộ Anvil để không phụ thuộc mạng, nhưng nhóm cũng triển khai toàn bộ hệ thống lên testnet Sepolia [@networks] để có minh chứng trên một mạng công khai. Script triển khai giống hệt bản cục bộ, chỉ khác tham số quản trị như đã nêu ở @tbl:govparams. Cả 9 hợp đồng đều được xác minh mã nguồn trên Etherscan, nghĩa là ai cũng có thể mở tab Code để đối chiếu mã nguồn với bytecode đang chạy, như @fig:verified cho thấy với hợp đồng Router.

![Hợp đồng Router đã được xác minh trên Etherscan](../report-assets/screens/s2-router-verified.png){#fig:verified width=13}

Sau khi triển khai, nhóm dùng một ví kiểm thử riêng để chạy thử các nghiệp vụ chính qua giao diện DApp nối với Sepolia. @tbl:sepoliatx liệt kê 8 giao dịch, cả 8 đều thành công (các giao dịch approve không liệt kê). Địa chỉ hợp đồng và link Etherscan của từng giao dịch nằm ở Phụ lục B.

Table: Các giao dịch thử trên Sepolia {#tbl:sepoliatx widths=1,5.5,4.5,2.5}
| STT | Nghiệp vụ | Hàm | Block |
|---|---|---|---|
| 1 | Nhận TKA từ faucet | `TokenA.faucet` | 12290534 |
| 2 | Nhận TKB từ faucet | `TokenB.faucet` | 12290537 |
| 3 | Thêm thanh khoản 100 TKA | `AMMRouter.addLiquidity` | 12290588 |
| 4 | Swap 10 TKA sang TKB | `AMMRouter.swapTokens` | 12290612 |
| 5 | Stake LP token | `StakingRewards.stake` | 12290618 |
| 6 | Nhận thưởng DEX | `StakingRewards.getReward` | 12290626 |
| 7 | Rút khỏi farm | `StakingRewards.exit` | 12290629 |
| 8 | Rút 50% thanh khoản | `AMMRouter.removeLiquidity` | 12290632 |

@fig:etherscan là giao dịch swap số 4 khi mở trên Etherscan, trạng thái Success. Nhóm nhận thấy Sepolia chậm hơn Anvil nhiều (khoảng 12 giây một block so với 2 giây), nên bản Sepolia chủ yếu dùng làm minh chứng, còn buổi demo vẫn chạy trên Anvil.

![Giao dịch swap trên Sepolia xem bằng Etherscan](../report-assets/screens/s1-etherscan-swap.png){#fig:etherscan width=14}

## Kịch bản demo và video {#sec:c5-demo}

Kịch bản demo đi theo đúng một vòng sử dụng của một DEX, chạy trên Anvil với pool ban đầu 10.000 TKA và 10.000 TKB. Video demo có phụ đề gồm sáu cảnh theo thứ tự:

1. Swap và cảnh báo sandwich.
2. Góp thanh khoản, xem bảng điều khiển pool để thấy phí đã vào pool.
3. Stake LP token, nhận thưởng DEX, rút khỏi farm.
4. Swap lớn kèm ghi chú đối soát, biên lai được đưa lên IPFS, rồi mở lại trên trang Lịch sử.
5. Ví kiểm toán bị từ chối, được cấp vai trò kiểm toán rồi đọc được biên lai.
6. Bỏ phiếu đổi phí từ 0,30% xuống 0,25%.

Video demo: [xem trên Google Drive](https://drive.google.com/file/d/1kqYxY7_2bp50Ll2oN5qgH9H56MuZ7oB5/view?usp=drive_link).

## Đối chiếu yêu cầu đề bài {#sec:c5-map}

@tbl:map đối chiếu từng yêu cầu của đề bài với chức năng tương ứng và nơi trình bày trong báo cáo.

Table: Đối chiếu yêu cầu đề bài với chức năng đã làm {#tbl:map widths=4.2,6,2.8}
| Yêu cầu | Chức năng đã làm | Trình bày ở |
|---|---|---|
| Thêm thanh khoản theo tỉ lệ giá | `addLiquidity` tính lượng tối ưu theo dự trữ | @sec:c4-router |
| Swap theo $x \cdot y = k$ | `swapTokens`, kiểm tra k có tính phí trong pool | @sec:c4-amm |
| Rút thanh khoản kèm phí | `removeLiquidity`, burn LP, trả token theo tỉ lệ | @sec:c4-token |
| Kiểm tra đủ thanh khoản | Lỗi `InsufficientLiquidity` khi pool rỗng hoặc lượng ra vượt dự trữ | @sec:c4-amm |
| Ràng buộc trượt giá | `amountOutMin` và hạn chót, lỗi `InsufficientOutput`, `Expired` | @sec:c4-router |
| Giao diện swap, tỉ giá theo thời gian thực | Trang Swap báo giá theo từng block, có price impact | @sec:c4-ui |
| Bảng điều khiển TVL, phần thưởng LP | Trang Pool: TVL, phí, phần thưởng dự kiến, farm | @sec:c4-ui |
| MetaMask, giá chính xác trước khi xác nhận | Đọc lại giá và chạy thử giao dịch ngay trước khi ký | @sec:c4-ui |
| Token list trên IPFS | JSON chuẩn Token Lists, logo SVG, CID trên Registry | @sec:c4-ipfs |
| Biên lai giao dịch lớn trên IPFS | Tự động tạo, mã hóa, xem lại theo mã giao dịch | @sec:c4-sec |
| Tài liệu đề xuất quản trị | PDF trên IPFS, CID trong mô tả đề xuất | @sec:c4-gov |
| Ít nhất 2 token ERC-20 | TestToken TKA, TKB (và DEXToken) | @sec:c4-token |
| LP token mint, burn | AMMPair là LP token, mint khi nạp, burn khi rút | @sec:c4-token |
| Staking (Yield Farming) | StakingRewards: stake LP nhận DEX | @sec:c4-staking |
| Fee Collection | Phí giao dịch (mặc định 0,30%) ở lại pool, k và $\sqrt{k}$ trên mỗi LP tăng | @sec:c4-amm |
| Triển khai testnet | 9 hợp đồng trên Sepolia, đã xác minh | @sec:c5-sepolia |
| Tính không lưu ký | Không có hàm rút tiền cho quản trị viên; khóa riêng nằm trong ví | @sec:c4-sec |

# PHẦN NÂNG CAO DỰA TRÊN BÀI BÁO KHOA HỌC {#sec:c6}

Một AMM $x \cdot y = k$ có ưu điểm là minh bạch: ai cũng thấy giá trong pool và các giao dịch đang chờ. Nhưng chính sự minh bạch đó lại tạo ra những rủi ro mà các nghiên cứu về DeFi đã chỉ ra, từ việc giao dịch bị chen ngang để trục lợi, thường gọi là MEV [@daian] tới việc nhà cung cấp thanh khoản bị arbitrageur lấy mất một phần giá trị. Trong phần nâng cao, nhóm chọn hai bài toán đã được nghiên cứu kỹ: tấn công sandwich theo bài báo của Zhou và cộng sự [@zhou], và tổn thất của nhà cung cấp thanh khoản so với tái cân bằng (LVR) theo hai bài báo của Milionis và cộng sự [@lvr; @lvrfee].

Cách làm của nhóm cho cả hai bài toán giống nhau. Trước tiên nhóm tái lập lại các con số của bài báo bằng code của mình, để chắc rằng mình hiểu đúng mô hình. Sau đó nhóm áp dụng mô hình vào chính pool của đồ án, đối chiếu với kết quả chạy thật trên chuỗi hoặc với mô phỏng, rồi mới đưa ra đề xuất. Mọi số liệu trích từ bài báo đều ghi kèm mục hoặc phương trình và phiên bản arXiv mà nhóm đã đọc, vì số mục có thể khác giữa các phiên bản. Những phần do nhóm tự đề xuất, không có trong bài báo, được ghi rõ là đề xuất của nhóm.

## Tấn công sandwich {#sec:c6-sw}

### Vấn đề

Khi một người dùng gửi lệnh swap, lệnh đó nằm trong mempool một lúc trước khi được đưa vào block, và ai cũng nhìn thấy nó. Một kẻ tấn công có thể chen một lệnh mua ngay trước (trả phí gas cao hơn để được xếp trước) và một lệnh bán ngay sau. Lệnh mua trước đẩy giá lên, lệnh của nạn nhân khớp ở giá xấu hơn nhưng vẫn nằm trong mức trượt giá cho phép nên không bị hủy, rồi kẻ tấn công bán ra ở giá cao đó để chốt lời. Lệnh của nạn nhân bị "kẹp" ở giữa nên gọi là sandwich. Trong thiết kế ở @sec:c4-router, mức trượt giá và hạn chót giúp giới hạn thiệt hại nhưng không chặn được hẳn kiểu tấn công này, nên nhóm muốn biết cụ thể với pool của mình thì thiệt hại là bao nhiêu và người dùng nên đặt trượt giá thế nào.

### Cơ chế theo bài báo

Bài báo của Zhou và cộng sự (bản arXiv 2009.14021v1) mô hình hóa kẻ tấn công A với hai giao dịch TA1 (mua trước) và TA2 (bán sau) bao quanh giao dịch nạn nhân TV (mục III-C, Hình 3) [@zhou]. Lợi nhuận của A là đầu ra của TA2 trừ đầu vào của TA1 (Phụ lục A-A, phương trình 14), trong đó lượng ra của mỗi giao dịch tính theo công thức tích hằng số có phí trên đầu vào (phương trình 4 và 7) [@zhou]. Điểm then chốt là A chỉ có thể đẩy giá tới mức nạn nhân vẫn nhận đúng bằng ngưỡng tối thiểu `amountOutMin` của mình, nếu đẩy thêm thì giao dịch nạn nhân bị hủy và A không kiếm được gì. Bài báo không đưa ra công thức đóng cho lượng mua trước tối ưu mà đưa ra một thủ tục (mục V) [@zhou]: tìm nhị phân lượng mua trước lớn nhất còn giữ nạn nhân trên ngưỡng, rồi dò quanh điểm đó vì các phép chia làm tròn nguyên.

Công thức tính lượng ra trong Router của nhóm có cùng dạng với phương trình 4 và 7 của Zhou và cộng sự [@zhou], phí cũng tính trên đầu vào, còn ngưỡng trượt giá s ứng với `amountOutMin = floor(báo giá × (1 − s))`, đúng như cách bài báo tính trượt giá. Nhờ vậy nhóm có thể dùng nguyên mô hình của bài báo cho pool của mình mà không phải sửa công thức.

### Tái lập số liệu của bài báo

Nhóm cài thủ tục ở mục V bằng Python rồi chạy với đúng ví dụ của bài báo: pool 7.377,53 ETH và 1.099.040,91 SAI, nạn nhân bán 40 ETH với trượt giá 0,5%. @tbl:sw-paper so sánh kết quả của nhóm với các số trong chú thích Hình 5, mục IV-A b và Hình 7 của bài báo [@zhou].

Table: Tái lập số liệu của Zhou và cộng sự (arXiv 2009.14021v1) [@zhou] {#tbl:sw-paper widths=7.5,2.8,2.8}
| Đại lượng | Bài báo | Nhóm |
|---|---|---|
| Lượng vào của TA1 (ETH) | 18,59 | 18,59 |
| Lượng ra của TA1 (SAI) | 2.754,32 | 2.754,32 |
| Lượng ra của TA2 (ETH) | 18,68 | 18,68 |
| Lợi nhuận ròng với chi phí 0,01 ETH (ETH) | 0,08 | 0,08 |
| Giao dịch nạn nhân nhỏ nhất còn bị tấn công có lãi (ETH, Hình 7) | 24,26 | 24,26 |

Như @tbl:sw-paper cho thấy, cả năm con số đều khớp với bài báo tới chữ số thập phân thứ hai. Nhóm coi đây là bước kiểm tra rằng mình đã hiểu đúng mô hình trước khi áp dụng vào pool của đồ án.

### Đối chiếu với kết quả chạy trên chuỗi

Bước tiếp theo là kiểm tra xem mô hình có đúng với hợp đồng thật của nhóm không. Nhóm dựng một chuỗi Anvil riêng với pool 10.000 TKA và 10.000 TKB, phí 0,30%, rồi cho một bot thực hiện đúng ba giao dịch TA1, TV, TA2 theo lượng mà mô hình tính ra. Nhóm chạy 15 trường hợp: nạn nhân bán 100, 500 hoặc 1.000 TKA, với trượt giá 0,5%, 1%, 2%, 5% hoặc 10%. @tbl:sw-chain trích kết quả; lợi nhuận là lợi nhuận gộp, tính bằng TKA và chưa trừ phí gas.

Table: Mô hình so với chạy thật trên Anvil (pool 10.000/10.000, phí 0,30%; mô hình và chạy trên Anvil trùng nhau tới từng wei nên chỉ ghi một bộ số) {#tbl:sw-chain widths=2.4,2.2,3,3,3}
| Nạn nhân (TKA) | Trượt giá | Mua trước (TKA) | Lãi của bot (TKA) | Nạn nhân mất (TKB) |
|---|---|---|---|---|
| 100 | 0,5% | 25,26 | 0,3510 | 0,4936 |
| 100 | 1% | 50,70 | 0,7016 | 0,9872 |
| 100 | 10% | 544,43 | 6,9390 | 9,8716 |
| 500 | 0,5% | 25,74 | 2,4547 | 2,3741 |
| 500 | 1% | 51,68 | 4,9077 | 4,7483 |
| 500 | 10% | 554,94 | 48,7925 | 47,4830 |
| 1.000 | 0,5% | 26,33 | 5,3064 | 4,5331 |
| 1.000 | 1% | 52,85 | 10,6072 | 9,0661 |
| 1.000 | 10% | 567,53 | 105,0722 | 90,6611 |

Ở cả 15 trường hợp (bảng chỉ trích 9), lợi nhuận của bot và thiệt hại của nạn nhân đo trên chuỗi trùng khớp với mô hình tới từng wei, và thứ tự trong block đúng là TA1, rồi TV, rồi TA2. Lấy ví dụ một người bán 1.000 TKA với trượt giá 1%, mức khá phổ biến: bot lãi 10,61 TKA còn người đó nhận ít hơn 9,07 TKB so với lúc không bị tấn công. Bảng cũng cho thấy lãi của bot tăng gần như tỉ lệ với mức trượt giá, nên trượt giá chính là "khoảng hở" mà người dùng tự mở ra cho kẻ tấn công.

### Mức trượt giá an toàn s*

Trong các biện pháp phòng thủ mà bài báo bàn tới, biện pháp làm được ngay trên thiết kế hiện tại mà không cần sửa hợp đồng là đặt trượt giá thấp (Phụ lục C-A-1, mục IX) [@zhou]. Từ đây nhóm đề xuất một chỉ số cụ thể cho người dùng; **đây là đề xuất của nhóm**, bài báo không định nghĩa chỉ số này. Gọi G là chi phí mà kẻ tấn công phải bỏ ra (gas, phí ưu tiên). Mức trượt giá an toàn s* là mức trượt giá lớn nhất mà lợi nhuận gộp của kẻ tấn công vẫn không vượt quá G, tức tấn công không còn có lãi. Vì lợi nhuận gộp luôn dương với mọi s > 0, s* chỉ có nghĩa khi đi kèm một mức chi phí G đã chọn; ngoài G, s* còn phụ thuộc vào lượng giao dịch, dự trữ của pool và mức phí. @tbl:sstar là s* trên pool demo với hai mức chi phí. Hai mức G = 0,05 và 0,5 TKA là giá trị minh họa do nhóm chọn, vì token thử không có giá gas thật để quy đổi.

Table: Mức trượt giá an toàn s* trên pool demo (một kẻ tấn công) {#tbl:sstar widths=4,4,4}
| Nạn nhân (TKA) | s* khi G = 0,05 TKA | s* khi G = 0,5 TKA |
|---|---|---|
| 100 | 0,0711% | 0,7123% |
| 500 | 0,0101% | 0,1018% |
| 1.000 | 0,0047% | 0,0470% |

@tbl:sstar cho thấy giao dịch càng lớn thì s* càng nhỏ, nghĩa là người giao dịch lớn càng phải đặt trượt giá chặt. Nhóm cũng chạy thử trường hợp cực đoan trượt giá bằng 0 trên chuỗi: với nạn nhân 500 TKA và ngưỡng đúng bằng báo giá, bot không tìm được cách kẹp nào có lãi; nhưng chỉ cần một giao dịch khác chen trước một lượng rất nhỏ là giao dịch nạn nhân bị hủy, người dùng giữ nguyên token và chỉ mất phí gas. Đây chính là đánh đổi mà bài báo đã nêu: trượt giá càng thấp thì càng khó bị tấn công nhưng giao dịch càng dễ bị hủy.

### Ứng dụng vào màn Swap

Để kết quả nghiên cứu có ích cho người dùng, nhóm đưa mô hình vào sản phẩm; **phần ứng dụng này là đề xuất và hiện thực của nhóm**. Backend có một API nhận token vào, lượng vào và mức trượt giá đang chọn, đọc dự trữ hiện tại của pool, rồi trả về lợi nhuận tối đa của kẻ tấn công và s* với G bằng 0,05 và 0,5 token (hai mức minh họa do nhóm chọn như trên). Trên màn Swap, nếu ở mức trượt giá đang chọn mà kẻ tấn công có thể có lãi, DApp hiện cảnh báo màu vàng kèm số lãi ước tính của kẻ tấn công, số tiền người dùng có thể mất, và nút "Dùng trượt giá an toàn" để chuyển sang s* (xem @fig:ui-swap). Nếu không có rủi ro thì DApp hiện một dòng xanh báo không có sandwich có lãi ở mức này.

### Những gì nhóm chưa làm và giới hạn

Bài báo còn bàn tới các biện pháp khác nhưng nhóm không làm, với lý do theo chính lập luận của bài báo. Giới hạn lượng vào (Phụ lục C-A-2) cần sửa Router. Cơ chế commit-reveal thông thường vẫn có thể bị kẹp theo xác suất (C-B-2a). Sắp xếp giao dịch công bằng (C-B-1) cần một tập nút được ủy quyền nên không còn là mạng không cần cấp phép. Giao dịch bí mật (C-B-3) không che được trạng thái pool của AMM tích hằng số [@zhou].

Mô hình của nhóm cũng có giới hạn. Nó chỉ xét một kẻ tấn công, không thông đồng với thợ đào hoặc người tạo khối hay dùng kênh gửi giao dịch riêng (ngoài mô hình ở mục III-B) [@zhou]. Khi có nhiều kẻ tấn công cạnh tranh, mô phỏng của bài báo cho thấy lợi nhuận kỳ vọng giảm 51,0%, 81,4% và 91,5% với 2, 5 và 10 kẻ tấn công (mục VII-C) [@zhou], nên s* tính cho một kẻ tấn công là ước lượng nghiêng về phía an toàn. Phần tấn công sandwich nhắm vào nhà cung cấp thanh khoản (mục III-D) [@zhou] nhóm chưa làm.

## LVR và phí động {#sec:c6-lvr}

### Vấn đề

Pool của đồ án định giá chỉ dựa vào dự trữ của chính nó. Khi giá của cặp token trên thị trường bên ngoài thay đổi, giá trong pool bị lệch, và arbitrageur sẽ giao dịch với pool để kéo giá về bằng giá ngoài, ăn phần chênh lệch. Phần lợi nhuận đó lấy từ nhà cung cấp thanh khoản. Milionis và cộng sự đo phần thiệt này bằng đại lượng loss-versus-rebalancing (LVR): mức thiệt của LP so với một danh mục tự tái cân bằng ở đúng giá thị trường (arXiv 2208.06046v6) [@lvr]. Nhóm muốn biết với phí cố định 0,30% của pool, LP có bù được phần thiệt này không, nhất là khi giá biến động mạnh.

### Cơ chế theo bài báo

Với pool tích hằng số và không có phí, tốc độ LVR trên mỗi đơn vị thời gian là

$$\ell = \frac{\sigma^2}{8} \cdot V$$

trong đó V là giá trị pool và σ là độ biến động của giá (arXiv 2208.06046v6, phương trình 19) [@lvr]. Khi có phí γ và block đến ngẫu nhiên, Milionis và cộng sự (arXiv 2305.14604v2) [@lvrfee] chỉ ra arbitrageur chỉ giao dịch khi giá lệch ra ngoài một vùng không giao dịch có độ rộng phụ thuộc phí, và xác suất có giao dịch arbitrage trong một block là

$$P_{\text{trade}} = \frac{1}{1 + \eta}$$

$$\eta = \frac{\gamma}{\sigma \sqrt{\Delta t / 2}}$$

với Δt là thời gian trung bình giữa hai block (mục 1.2, Định lý 1) [@lvrfee]. Với pool tích hằng số, bài báo này còn cho công thức dạng đóng của lợi nhuận arbitrage và phí arbitrage trả cho pool (Hệ quả 2) [@lvrfee]. Nói cách khác, phí càng cao so với biến động trong một block thì arbitrageur càng ít khi giao dịch được, và phần LVR họ lấy đi càng nhỏ.

### Mô phỏng

Nhóm viết một mô phỏng theo đúng mô hình ở mục 2–3 của Milionis và cộng sự [@lvrfee]: giá ngoài đi theo chuyển động Brown hình học (với giả định đối xứng $\mu = \sigma^2/2$, Giả định 2), block đến theo quá trình Poisson trung bình 12 giây, và ở mỗi block một arbitrageur kéo giá pool về mép của vùng không giao dịch. Mỗi kịch bản chạy 1.000.000 block. Mọi đại lượng tính bằng bp mỗi ngày trên giá trị pool. Trước khi dùng mô phỏng, nhóm đối chiếu với công thức của bài báo ở độ biến động 5% mỗi ngày, như @tbl:lvr-check.

Table: Kiểm tra mô phỏng với công thức của bài báo (σ = 5%/ngày, bp/ngày) [@lvrfee; @lvr] {#tbl:lvr-check widths=6.5,3.3,3.3}
| Đại lượng | Mô phỏng | Bài báo |
|---|---|---|
| Phí 0: lợi nhuận arbitrage so với $\sigma^2/8$ (2208.06046v6, pt. 19) | 3,114 ± 0,007 | 3,125 |
| Phí 30 bp: lợi nhuận arbitrage (2305.14604v2, Hệ quả 2) | 0,376 | 0,382 |
| Phí 30 bp: phí arbitrage trả cho LP (2305.14604v2, Hệ quả 2) | 2,718 | 2,743 |

Như @tbl:lvr-check, dòng đầu khớp với công thức trong phạm vi 3 sai số chuẩn; hai dòng có phí lệch so với công thức khoảng 1,6% (0,376 so với 0,382) và 0,9% (2,718 so với 2,743), đủ nhỏ để nhóm dùng mô phỏng cho các bước sau. Sau đó nhóm chạy với phí cố định 30 bp ở nhiều mức biến động. Để tính lãi ròng của LP, nhóm phải giả định thêm một lượng giao dịch thông thường (không phải arbitrage) bằng 30% giá trị pool mỗi ngày, tức phí từ giao dịch thường là 9 bp mỗi ngày; **giả định này là của nhóm**, bài báo không có. Lãi ròng của LP bằng phí từ giao dịch thường trừ đi lợi nhuận của arbitrageur. Phí mà arbitrageur trả đã nằm sẵn trong LVR (LVR bằng lợi nhuận arbitrage cộng phí arbitrage), nên phần LP thật sự mất vào tay arbitrageur, sau khi đã tính phần phí họ trả, đúng bằng lợi nhuận arbitrage.

@tbl:lvr-static cho thấy với phí cố định, LP lãi khoảng +8,6 bp mỗi ngày khi biến động 5% nhưng lỗ khoảng −8,9 bp mỗi ngày khi biến động 20%. Lý do là LVR tăng theo bình phương của σ (từ 3,10 lên 50,03 khi σ tăng 4 lần), còn phí thì đứng yên, nên khi thị trường biến động mạnh, phí không còn đủ để bù.

Table: Phí cố định 30 bp ở các mức biến động (bp/ngày) {#tbl:lvr-static widths=3.4,3.2,3.4,3.4}
| σ mỗi ngày | LVR | Lợi nhuận arbitrage | Lãi ròng của LP |
|---|---|---|---|
| 2,5% | 0,77 | 0,05 | +8,95 |
| 5% | 3,10 | 0,38 | +8,62 |
| 10% | 12,52 | 2,73 | +6,27 |
| 20% | 50,03 | 17,93 | −8,93 |

### Đề xuất phí động

Từ kết quả trên, **nhóm đề xuất một công thức phí động; đây là đề xuất của nhóm**, hai bài báo không đưa ra công thức phí nào. Ý tưởng lấy từ Định lý 3 và 4 của Milionis và cộng sự (arXiv 2305.14604v2) [@lvrfee]: khi block đến dày và phí nhỏ, lợi nhuận arbitrage xấp xỉ $\text{LVR} \times P_{\text{trade}}$ còn phí arbitrage trả cho pool xấp xỉ $\text{LVR} \times (1 - P_{\text{trade}})$, tức LVR được chia giữa arbitrageur và LP theo $P_{\text{trade}}$, mà $P_{\text{trade}}$ chỉ phụ thuộc vào η. Vì vậy nếu giữ η cố định khi σ thay đổi thì phần LVR rơi vào tay arbitrageur cũng giữ cố định. Từ đó nhóm đặt phí theo độ biến động ước lượng $\hat{\sigma}$:

$$f = \clamp\left( \eta^{*} \cdot \hat{\sigma} \cdot \sqrt{\Delta t / 2}, \; 5\text{ bp}, \; 100\text{ bp} \right)$$

trong đó $\eta^{*}$ được chọn để f = 30 bp khi σ = 5% mỗi ngày, còn giới hạn trên 100 bp đúng bằng trần phí 1% của pool. @fig:lvr-arb so sánh lợi nhuận của arbitrageur (cũng chính là phần LP bị lấy đi) giữa phí cố định và phí động.

![Lợi nhuận arbitrage: phí cố định 30 bp và phí động](../report-assets/slides/assets/lvr-arb.png){#fig:lvr-arb width=13 border=0}

Như @fig:lvr-arb cho thấy, khi biến động 20% mỗi ngày, phí động giảm lợi nhuận arbitrage từ 17,93 xuống 7,19 bp mỗi ngày (giảm 60%); khi biến động 10%, từ 2,73 xuống 1,53 (giảm 44%). Ở 5% hai cách cho cùng kết quả vì phí động lúc đó đúng bằng 30 bp, còn ở 2,5% phí động hạ phí xuống nên arbitrageur lấy được nhiều hơn một chút (0,09 so với 0,05).

Tuy vậy, phí động không phải lúc nào cũng tốt hơn. Lượng giao dịch thông thường thay đổi thế nào khi phí đổi là điều bài báo không nói tới, nên nhóm thử ba mức nhạy ε, **đây cũng là giả định của nhóm**: ε = 0 là lượng giao dịch không đổi, ε = 1 là lượng giao dịch tỉ lệ nghịch với phí, ε = 2 là tỉ lệ nghịch với bình phương phí. Ngoài 4 mức biến động ở trên, nhóm tự thiết kế thêm một kịch bản biến động xen kẽ 5% và 20% theo từng ngày. Trên 15 tổ hợp (5 kịch bản biến động nhân 3 mức nhạy), phí động khi biết đúng σ cho LP lãi ròng kém hơn phí cố định ở 3 tổ hợp: biến động thấp (2,5%) với ε = 0 và ε = 1, khi lượng giao dịch không tăng đủ bù việc hạ phí; và biến động 10% với ε = 2, khi lượng giao dịch giảm mạnh vì phí tăng.

Nếu $\hat{\sigma}$ được ước lượng từ giá bên ngoài thay vì biết đúng σ, thì ở σ = 5% với ε = 0 và ε = 1 kết quả cũng thấp hơn phí cố định một chút (khoảng 0,01 và 0,001 bp mỗi ngày), tức nếu đếm chặt là 5/15; tuy vậy ở mức biến động này hai cách gần như bằng nhau vì phí động lúc đó vốn xấp xỉ 30 bp. Nhóm cũng thấy rằng nếu ước lượng $\hat{\sigma}$ chỉ từ giá của chính pool thì $\hat{\sigma}$ bị lệch thấp, vì vùng không giao dịch che mất phần lớn biến động của giá ngoài; ở 5% mỗi ngày, cách này chỉ đặt được khoảng 14 bp thay vì 30 bp. Vì vậy muốn dùng phí động thật thì cần một nguồn giá bên ngoài.

### Đưa phí động lên chuỗi

Phí động hiện mới chạy trong mô phỏng, nhóm chưa đưa vào hợp đồng. Với thiết kế hiện tại, phí chỉ đổi được qua một vòng quản trị đầy đủ (đề xuất, bỏ phiếu, chờ Timelock), mất vài phút trên Sepolia trong cấu hình rút ngắn, còn trên mạng thật thường là nhiều ngày, quá chậm so với tốc độ thay đổi của biến động. Cách nhóm đề xuất cho bước tiếp theo là thêm một vai trò cập nhật phí riêng, chỉ được đổi phí trong một khoảng do quản trị quy định, mỗi lần đổi một bước nhỏ và không quá một lần trong một khoảng thời gian; một tiến trình ở Backend đọc giá ngoài, tính $\hat{\sigma}$ và gửi mức phí mới. Như vậy nếu khóa của tiến trình này bị lộ thì thiệt hại cũng chỉ nằm trong khoảng mà quản trị đã cho phép. Cách này cần sửa quyền của AMMPair và thêm một giả định tin cậy vào nguồn giá ngoài, nên nhóm để lại cho hướng phát triển. Trong lúc chờ, cộng đồng vẫn có thể dùng kết quả mô phỏng để bỏ phiếu chọn một mức phí cố định phù hợp cho từng giai đoạn, qua cơ chế quản trị đã có.

# KẾT LUẬN {#sec:c7}

## Kết quả đạt được

Trong phạm vi đồ án, nhóm đã xây dựng được một DEX dựa trên AMM $x \cdot y = k$ chạy trọn vẹn từ hợp đồng tới giao diện. Phần hợp đồng gồm 7 file nguồn, triển khai thành 9 hợp đồng trên Sepolia và đều đã xác minh mã nguồn. Hệ thống có đủ ba nghiệp vụ thêm thanh khoản, swap và rút thanh khoản với kiểm tra thanh khoản và trượt giá; có LP token mint, burn theo phần góp vốn, phí giao dịch (mặc định 0,30%) tự động ở lại pool cho LP, staking LP để nhận thưởng DEX, và quản trị on-chain cho phép cộng đồng đổi phí qua Timelock với trần 1%. Dữ liệu bổ trợ gồm danh sách token, logo, tài liệu đề xuất và biên lai giao dịch lớn được lưu trên IPFS; quyền ghi danh sách token và biên lai được kiểm soát bằng RBAC trên chuỗi, tài liệu đề xuất cần người ký có đủ 1.000 DEX phiếu, còn quyền đọc biên lai được kiểm soát bằng mã hóa AES-256-GCM, HKDF, RSA-OAEP kết hợp xác thực chữ ký ví. Hệ thống có 141 test Foundry và 49 test pytest đều đạt, độ phủ dòng mã hợp đồng 97,9%, và chạy tự động qua CI.

Ở phần nâng cao, nhóm tái lập được các con số của bài báo về tấn công sandwich, cho thấy mô hình khớp với kết quả chạy thật trên pool của đồ án tới từng wei ở cả 15 trường hợp thử, và đưa ra cảnh báo kèm mức trượt giá an toàn ngay trên màn Swap. Với LVR, mô phỏng của nhóm khớp với công thức của bài báo, cho thấy phí cố định 30 bp không bù được tổn thất của LP khi giá biến động mạnh, và đề xuất phí động giảm lợi nhuận arbitrage 60% ở mức biến động 20% mỗi ngày.

## Hạn chế

Bên cạnh kết quả, nhóm nhận thấy đồ án còn một số hạn chế ở ba mảng.

Về phân quyền và mã hóa, quyền quản trị Registry vẫn do một ví riêng giữ để demo nhanh, chưa chuyển cho Timelock. Máy chủ suy ra được mọi khóa biên lai, nên đây là mô hình lưu ký khóa chứ chưa phải mã hóa đầu-cuối; mọi kiểm toán viên dùng chung một cặp khóa RSA, và thu hồi vai trò không chặn được người đã giữ khóa riêng mở các biên lai cũ. Khóa giải mã đi qua HTTP trên máy cục bộ, chưa có TLS.

Về phạm vi hệ thống, hệ thống chỉ có một pool và token thử nghiệm, thời gian quản trị rất ngắn so với thực tế, và phần thưởng staking trong khoảng không ai stake bị bỏ phí.

Về phần nâng cao, phí động mới dừng ở mô phỏng, phụ thuộc vào giả định về lượng giao dịch thông thường và cần một nguồn giá bên ngoài; trong 15 tổ hợp mô phỏng vẫn có 3 tổ hợp phí động (khi biết đúng độ biến động) kém hơn phí cố định.

## Hướng phát triển

Từ các hạn chế trên, nhóm thấy một số hướng có thể làm tiếp. Trước hết là chuyển quyền quản trị Registry cho Timelock để mọi thay đổi quyền đều phải qua bỏ phiếu. Phần mã hóa có thể chuyển sang khóa riêng cho từng kiểm toán viên, quản lý khóa chủ bằng một dịch vụ quản lý khóa (KMS) và dùng TLS khi truyền khóa. Phí động có thể được đưa lên chuỗi bằng một vai trò cập nhật phí bị giới hạn trong khoảng do quản trị quy định, như đã phân tích ở @sec:c6-lvr. Cuối cùng là thêm hợp đồng Factory để hỗ trợ nhiều cặp token, và đo lượng giao dịch thực tế để kiểm chứng lại các giả định của mô phỏng.

#* TÀI LIỆU THAM KHẢO
[[REFS]]

#* PHỤ LỤC

##* Phụ lục A. Hướng dẫn cài đặt và chạy

Hệ thống chạy trên Linux (nhóm dùng Ubuntu 24.04); máy Windows có thể dùng WSL2 với Ubuntu. Các công cụ cần cài và các phiên bản cụ thể mà nhóm dùng được liệt kê trong @tbl:install. Kho mã nguồn có tài liệu cài đặt riêng ghi đầy đủ từng lệnh, ở đây nhóm chỉ mô tả các bước chính.

Table: Công cụ cần cài {#tbl:install widths=4,3,6}
| Công cụ | Phiên bản | Dùng cho |
|---|---|---|
| Foundry (forge, anvil, cast) | 1.9.0 | Biên dịch, test, chạy chuỗi cục bộ, triển khai |
| Python | 3.12 | Backend, công cụ kiểm toán, mô phỏng nghiên cứu |
| Node.js | 24 | Giao diện DApp |
| Kubo (IPFS) | 0.43.1 | Node IPFS cục bộ |
| MetaMask | bản mới | Ví trên trình duyệt |

Các bước chạy bản demo cục bộ như sau:

1. Tải mã nguồn, cài thư viện Python cho Backend trong một môi trường ảo riêng và cài thư viện cho giao diện.
2. Tạo file cấu hình bí mật cho Backend từ file mẫu: khóa chủ của máy chủ (sinh ngẫu nhiên 32 byte), khóa riêng của ví Backend, đường dẫn khóa công khai của kiểm toán viên. Cặp khóa RSA của kiểm toán viên được sinh bằng script đi kèm; khóa riêng chỉ để trên máy kiểm toán viên.
3. Khởi tạo node IPFS một lần.
4. Chạy script khởi động: script lần lượt bật Anvil, triển khai và nạp dữ liệu ban đầu cho các hợp đồng, đưa danh sách token lên IPFS, rồi bật Backend và giao diện. Địa chỉ và ABI của các hợp đồng được xuất ra một file cấu hình chung mà Backend và giao diện cùng đọc.
5. Trong MetaMask, thêm mạng Anvil cục bộ và nhập sáu tài khoản mặc định của Anvil, đặt tên theo vai trò: quản trị, LP, người giao dịch, cộng đồng, kiểm toán viên, Backend.
6. Mở giao diện trên trình duyệt, kết nối ví người giao dịch và kiểm tra pool có dự trữ 10.000 TKA và 10.000 TKB.

Một vài lỗi nhóm hay gặp khi chạy: sau khi khởi động lại chuỗi từ đầu, MetaMask còn giữ nonce cũ nên giao dịch bị treo, cần xóa dữ liệu hoạt động của từng tài khoản trong MetaMask; nếu báo cổng đã được dùng thì tắt tiến trình cũ còn chạy; nếu Kubo báo chưa có kho dữ liệu thì khởi tạo node IPFS trước.

##* Phụ lục B. Địa chỉ hợp đồng trên Sepolia

Các hợp đồng được triển khai trên Sepolia ở block 12277309 và đều đã được xác minh mã nguồn. @tbl:addr liệt kê địa chỉ; trang Etherscan của mỗi hợp đồng có dạng <https://sepolia.etherscan.io/address/> kèm địa chỉ ở cuối.

Table: Địa chỉ các hợp đồng trên Sepolia {#tbl:addr widths=3.6,9.4}
| Hợp đồng | Địa chỉ |
|---|---|
| AMMPair | `0x9312F86fD6bFb69525ABa2Ce2aC3e70dC0b788f2` |
| AMMRouter | `0x2b4c1227e22b16C23B21428A500350eb2d1D1F97` |
| DEXGovernor | `0x50f93c7aBe5cC02bF1577085804C79225D24040A` |
| DEXRegistry | `0x3802192ED532D60375c1AdC4849f1E49a78bc3AD` |
| DEXToken | `0xad67EAddAc2BDb4B2b535d83970c823D583eB69f` |
| StakingRewards | `0x13F1b47221e78B2BFC7f12Eb99Eb28959D60c0CC` |
| Timelock | `0x37876CFEBeBE05066bc54399cccCf4Ee0Ad8FbB9` |
| TokenA (TKA) | `0x8eBFDBa48A65EA5e4C5D8169eFa15B9BeA75fC08` |
| TokenB (TKB) | `0x41017421402887472BD4C928e8c05522a204890b` |

Tám giao dịch thử ở @tbl:sepoliatx xem được trên Etherscan tại các link trong @tbl:txlinks.

Table: Link Etherscan của các giao dịch thử trên Sepolia {#tbl:txlinks widths=3.4,9.6}
| Giao dịch | Link |
|---|---|
| 1. Faucet TKA | <https://sepolia.etherscan.io/tx/0x81bf5c071554437b88d584e7915b0453b8c5ece2cfe3e426afa2761d9496149a> |
| 2. Faucet TKB | <https://sepolia.etherscan.io/tx/0x3aba125d2297123a1d77a0fff5b072817b5f3bb13c003884880d9ce27417320f> |
| 3. Thêm thanh khoản | <https://sepolia.etherscan.io/tx/0x47afa17a41f7d5184b09ce24867c9f339480025e880eccef664ad3c9e763c4d1> |
| 4. Swap 10 TKA | <https://sepolia.etherscan.io/tx/0x5ead07619317e89b73a270ab986950cac53f00ea72e39527c970984a9ea68888> |
| 5. Stake LP | <https://sepolia.etherscan.io/tx/0xb29863186dd96730f314bee8e191cf1f4399b6aae1a4911e17e5cce2c54d6067> |
| 6. Nhận thưởng DEX | <https://sepolia.etherscan.io/tx/0xccc104a7bb5de17044f6a06825b66390db5b2f6b2bd3cc5d063f7241a5e3403e> |
| 7. Rút khỏi farm | <https://sepolia.etherscan.io/tx/0x309e3da1e3b6edb7823f6c4ded777edf41417b3e54b58931c1c1cc6d531c6e3c> |
| 8. Rút 50% thanh khoản | <https://sepolia.etherscan.io/tx/0xd8ceda7a95345d915123badb985f992453614500394af0b884973b2d4344cd8f> |

##* Phụ lục C. Bảng phân công chi tiết

@tbl:assign2 ghi chi tiết hơn phần việc của từng thành viên so với @tbl:assign ở Chương 1.

Table: Phân công chi tiết theo thành viên {#tbl:assign2 widths=4,9}
| Thành viên | Công việc |
|---|---|
| Phạm Nguyễn Thanh Sơn (nhóm trưởng) | Lõi AMM: hợp đồng AMMPair và AMMRouter; triển khai và xác minh trên Sepolia; phần nâng cao về tấn công sandwich và LVR |
| Trần Tuấn Minh | Token (TestToken, DEXToken); StakingRewards; quản trị (DEXGovernor, Timelock); phân quyền RBAC |
| Võ Thanh Nhàn | Giao diện DApp; kịch bản demo; slide thuyết trình; video demo có phụ đề |
| Lê Gia Quyền | Backend; lưu trữ IPFS; mã hóa biên lai; trang Lịch sử; biên tập báo cáo |
