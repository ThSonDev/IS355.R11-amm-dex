# Kịch bản thuyết trình

Sinh tự động từ slides.md, đừng sửa tay.

## Sơn (S01–S09, ~5:00)

**S01 · Xây dựng sàn giao dịch phi tập trung (DEX) dựa trên AMM** (15s)

Em chào thầy và các bạn. Nhóm em gồm bốn thành viên: Sơn, Minh, Nhàn và Quyền. Đề tài của nhóm là xây dựng một sàn giao dịch phi tập trung dựa trên AMM, theo mô hình của Uniswap V2.

**S02 · Nội dung trình bày** (15s)

Bài trình bày đi theo đường đi của một giao dịch: từ bài toán, hợp đồng lõi, token, giao diện, lưu trữ trên IPFS, rồi đến phần nghiên cứu nâng cao. Phần nào do ai làm thì người đó trình bày.

**S03 · Sàn tập trung và sàn phi tập trung khác nhau ở chỗ ai giữ tiền** (35s)

Đầu tiên là bài toán. Khi giao dịch trên sàn tập trung, tiền của mình nằm trong tay sàn, giá do sàn quyết định, và nếu sàn đóng cửa hay bị hack thì người dùng có thể mất tiền hoặc bị khóa rút. Với DEX, tiền luôn nằm trong ví của người dùng, giá do một công thức công khai trong hợp đồng quyết định, và hợp đồng vẫn chạy dù không có ai vận hành. Vì vậy DEX giảm được rủi ro đối tác.

**S04 · Giá trong pool thay đổi theo lượng token được đổi** (35s)

Vậy giá trên DEX hình thành thế nào? Pool chứa hai kho token, ở đây là mười nghìn TKA và mười nghìn TKB. Hợp đồng giữ cho tích hai kho không đổi, nên đưa TKA vào thì lấy TKB ra ít hơn tương ứng. Như bảng bên phải, đổi 100 TKA thì nhận gần 99 TKB, nhưng đổi 1.000 TKA thì chỉ nhận khoảng 907. Lệnh càng lớn thì giá càng bất lợi, và giao diện của nhóm cho người dùng thấy con số này trước khi bấm.

**S05 · Kiến trúc hệ thống** (45s)

Đây là kiến trúc tổng thể. Người dùng ký bằng ví, giao diện React đọc giá và gửi giao dịch lên blockchain, nơi có chín hợp đồng viết bằng Solidity. Khi có lệnh swap, backend FastAPI nghe sự kiện, tạo biên lai, mã hóa rồi đẩy lên IPFS. Auditor có thể tải biên lai về và giải mã bằng khóa riêng. Điểm quan trọng là backend không giữ token nào, tiền chỉ đi giữa ví người dùng và hợp đồng.

**S06 · Một lệnh swap lớn đi qua hệ thống như thế nào** (45s)

Để dễ hình dung, mình đi theo một lệnh swap lớn. Người dùng nhập số lượng, giao diện đọc giá từ hợp đồng và chạy thử giao dịch, nếu sẽ lỗi thì báo ngay. Sau đó ví ký, router chuyển token vào pool, pool tính theo công thức và phát ra sự kiện. Backend bắt được sự kiện, thấy đây là lệnh lớn nên tạo biên lai, mã hóa, đưa lên IPFS và ghi mã lên chuỗi. Cuối cùng người dùng mở trang Lịch sử là xem lại được biên lai.

**S07 · Ba nghiệp vụ chính: góp vốn, đổi token, rút vốn** (40s)

Phần lõi có ba nghiệp vụ đúng như đề bài. Góp vốn: người dùng đưa cả hai token theo tỉ lệ của pool và nhận về LP token. Đổi token: đưa một loại vào, nhận loại kia ra, đã trừ phí 0,3%. Rút vốn: trả LP token và nhận lại hai token, kèm phần phí tích lũy trong thời gian góp.

**S08 · Các ràng buộc kiểm tra trong hợp đồng** (35s)

Để bảo vệ người dùng, hợp đồng có sáu ràng buộc. Hai ràng buộc đề bài yêu cầu là pool phải đủ thanh khoản, và kiểm tra trượt giá: nếu số nhận được thấp hơn mức tối thiểu người dùng đặt thì giao dịch bị hủy. Ngoài ra còn kiểm tra hạn của lệnh, giới hạn phí tối đa 1%, và chống tấn công gọi lặp.

**S09 · Kiểm thử và triển khai lên Sepolia** (35s)

Về kiểm thử, nhóm có 141 test cho hợp đồng, trong đó có test ngẫu nhiên để chắc rằng tích hai kho không bao giờ giảm sau swap. Test chạy qua gần 98% số dòng code và tự chạy lại mỗi lần đổi code. Cả chín hợp đồng đã được triển khai lên mạng thử Sepolia và công khai mã nguồn trên Etherscan. Tiếp theo, bạn Minh sẽ trình bày phần token.

## Minh (S10–S13, ~2:40)

**S10 · Các token trong hệ thống** (40s)

Em xin trình bày phần token. Hệ thống có bốn token, đều theo chuẩn ERC-20. TKA và TKB là cặp được giao dịch, ai cũng có thể nhận thử 1.000 token mỗi ngày. LP token là giấy chứng nhận phần vốn góp, được tạo ra khi góp và bị hủy khi rút. Còn DEX là token thưởng, đồng thời dùng để bỏ phiếu.

**S11 · LP nhận thu nhập từ phí swap và staking** (45s)

Người góp vốn có hai nguồn thu. Thứ nhất là phí: mỗi lệnh swap để lại 0,3% trong pool, nên khi rút, LP nhận lại nhiều hơn lúc góp, như hình bên trái. Thứ hai là staking: LP gửi LP token vào hợp đồng staking để nhận thêm token DEX theo thời gian, hình bên phải là phần thưởng đang tích lũy.

**S12 · Đổi phí qua bỏ phiếu và timelock** (45s)

Phí giao dịch không do admin quyết định mà do cộng đồng bỏ phiếu. Ai có từ 1.000 DEX thì tạo được đề xuất, mọi người bỏ phiếu, sau đó thay đổi phải chờ qua timelock rồi mới có hiệu lực, để mọi người kịp xem. Trong demo, nhóm đã đề xuất và thực thi thành công việc giảm phí từ 0,3% xuống 0,25%.

**S13 · Phân quyền theo vai trò, lưu trên hợp đồng** (30s)

Cuối cùng là phân quyền. Có ba vai trò: quản lý danh sách token, ghi biên lai và kiểm toán. Các quyền này lưu ngay trên hợp đồng chứ không nằm trên server, nên ai có quyền gì đều kiểm tra được công khai. Tiếp theo, bạn Nhàn sẽ giới thiệu giao diện.

## Nhàn (S14–S16, ~4:50)

**S14 · Màn Swap** (45s)

Em xin giới thiệu giao diện. DApp có bốn màn hình: Swap, Pool, Lịch sử và Quản trị, mọi thao tác đều ký bằng ví. Ở màn Swap, khi nhập số lượng thì tỉ giá, price impact, phí và số nhận tối thiểu cập nhật ngay. Trước khi mở ví, giao diện chạy thử giao dịch, nếu sẽ lỗi thì báo ngay bằng tiếng Việt và người dùng không mất phí gas.

**S15 · Màn Pool** (35s)

Màn Pool dành cho người góp vốn. Bên trái là tổng giá trị trong pool, phần sở hữu của mình, phí đã tích lũy và phần thưởng dự kiến. Bên phải là biểu đồ giá, dựng từ lịch sử giao dịch trên chuỗi.

**S16 · Video demo** (3:30)

Sau đây nhóm em xin chiếu video demo toàn bộ luồng, có phụ đề. (Chuyển sang cửa sổ video. Chiếu xong:) Tiếp theo, bạn Quyền sẽ trình bày phần IPFS và mã hóa.

## Quyền (S17–S19, ~2:10)

**S17 · Dữ liệu lưu trên IPFS** (40s)

Em xin trình bày phần lưu trữ. Hệ thống lưu bốn loại dữ liệu trên IPFS: danh sách token dạng JSON, logo dạng ảnh, biên lai giao dịch đã mã hóa và tài liệu đề xuất dạng PDF. Trên chuỗi chỉ lưu mã CID, giống như dấu vân tay của file. Chỉ cần sửa một byte thì mã này đổi, nên không ai sửa lén được.

**S18 · Biên lai cho giao dịch lớn** (45s)

Biên lai được tạo tự động. Khi có lệnh swap từ 2% lượng token trong pool trở lên, backend tạo biên lai, mã hóa bằng AES-256, đẩy lên IPFS và ghi mã CID lên chuỗi. Ghi chú của người dùng cũng được mã hóa trước khi rời trình duyệt. Khi người dùng mở trang Lịch sử và bấm xem phiếu, trình duyệt tự tải và giải mã, như hình bên phải.

**S19 · Ai được đọc biên lai** (45s)

Vậy ai được đọc biên lai? Người giao dịch ký một tin nhắn bằng ví để chứng minh mình là chủ giao dịch, sau đó mới nhận được khóa giải mã. Auditor thì có khóa được mã hóa riêng bằng RSA, và quyền được kiểm tra trên hợp đồng mỗi lần đọc. Hình trên là ví chưa có quyền bị từ chối, hình dưới là sau khi được cấp quyền thì đọc được. Em xin chuyển lại cho bạn Sơn.

## Sơn (S20–S27, ~5:05)

**S20 · Giao dịch đang chờ thì ai cũng nhìn thấy** (35s)

Phần nâng cao, nhóm chọn hai bài báo khoa học về hai rủi ro có thật trên các sàn AMM. Rủi ro đầu tiên đến từ việc giao dịch đang chờ thì ai cũng thấy. Khi bạn gửi lệnh mua và cho phép trượt giá 1%, lệnh đó nằm chờ công khai vài giây trước khi vào block. Mức 1% giúp lệnh không bị hủy, nhưng cũng chính là khoảng hở mà bot có thể lợi dụng.

**S21 · Sandwich attack: kẹp lệnh của bạn ở giữa** (45s)

Cách bot lợi dụng gọi là sandwich attack, tức là kẹp lệnh của bạn ở giữa. Bot mua trước để đẩy giá lên, lệnh của bạn vẫn khớp vì còn trong mức 1%, rồi bot bán ngay sau để chốt lời. Trên pool demo của nhóm, với lệnh 1.000 TKA, bot lời khoảng 10,6 TKA. Bài báo của Zhou và cộng sự tính được lệnh tấn công tối ưu, và chỉ ra rằng trượt giá đặt càng thấp thì bot càng khó có lời.

**S22 · Nhóm tái lập bài báo và cảnh báo ngay trên màn Swap** (45s)

Nhóm tái lập các con số trong bài báo trên code của mình và ra đúng các giá trị đó; chạy thật trên chuỗi thì 15 trên 15 trường hợp khớp với mô hình. Từ kết quả này, nhóm đưa vào sản phẩm: màn Swap tự tính mức trượt giá an toàn cho từng lệnh, hiện cảnh báo, và người dùng chỉ cần bấm một nút để dùng mức đó.

**S23 · LP bị thiệt khi giá bên ngoài thay đổi** (35s)

Rủi ro thứ hai thuộc về người góp vốn. Khi giá TKA trên sàn lớn tăng, pool vẫn giữ giá cũ vì pool chỉ đổi giá khi có người giao dịch. Arbitrageur sẽ mua TKA rẻ từ pool rồi bán ra ngoài, phần chênh lệch đó là thiệt hại của LP. Phí 0,3% bù lại được một phần, câu hỏi là phí cố định có đủ bù hay không.

**S24 · Bài báo đo được thiệt hại đó, và phí cố định không đủ khi giá biến động mạnh** (40s)

Bài báo của Milionis và cộng sự gọi thiệt hại này là LVR, và chỉ ra nó tăng theo bình phương độ biến động: giá biến động gấp đôi thì thiệt hại gấp bốn. Nhóm viết mô phỏng một triệu block và ra 3,114, rất sát con số lý thuyết 3,125. Với phí cố định 0,3%, khi thị trường ổn định thì LP vẫn lãi, nhưng khi giá biến động 20% một ngày thì LP bắt đầu lỗ.

**S25 · Đề xuất của nhóm: phí tăng khi thị trường biến động** (45s)

Từ đó nhóm đề xuất phí động: thị trường biến động mạnh thì phí tăng, thị trường yên thì phí giảm, trong khoảng 0,05% đến 1%. Khi biến động 20% một ngày, lợi nhuận của arbitrageur giảm 60%. Tuy vậy, phí động chưa phải lúc nào cũng tốt hơn: có 3 trên 15 kịch bản nó còn kém phí cố định, và muốn chạy thật thì cần nguồn giá từ bên ngoài. Công thức này là đề xuất của nhóm, bài báo không đưa ra. Còn việc đổi phí trên chuỗi thì đã có sẵn qua bỏ phiếu.

**S26 · Đối chiếu với rubric** (30s)

Đối chiếu với rubric: hợp đồng có ba nghiệp vụ, sáu ràng buộc và đã chạy trên Sepolia. Giao diện có bốn màn hình và có mã hóa AES, RSA. IPFS lưu bốn loại dữ liệu và có phân quyền. Có bốn token với ba nghiệp vụ sử dụng. Cột bên phải là slide minh chứng cho từng phần.

**S27 · Kết luận** (30s)

Tóm lại, nhóm đã xây dựng một DEX không lưu ký chạy trên Sepolia, có 190 test tự động, và tái lập được hai bài báo, đưa một kết quả vào sản phẩm. Hướng phát triển tiếp theo là hỗ trợ nhiều cặp token, dùng nguồn giá ngoài cho phí động, và kiểm toán bảo mật độc lập. Nhóm em xin cảm ơn thầy và các bạn đã lắng nghe.

Tổng thời lượng: 19:45
