# Checklist bảo mật smart contract (SC-22)

> Người rà: Minh · Ngày: 01/12/2026 · Phạm vi: mọi contract trong `contracts/src/` trên `main` (sau SC-20) và script `Deploy.s.sol`, `Seed.s.sol`.
> Tiêu chí: [ARCHITECTURE mục 8](ARCHITECTURE.md#8-bảo-mật) và bảng quyền [mục 4.8](ARCHITECTURE.md#48-ai-giữ-quyền-gì).
> Ký hiệu: ✅ Đạt · ❌ Không đạt · ➖ Không áp dụng · ⚠️ Đạt nhưng có hạn chế đã chấp nhận (ghi ở mục 5).

Kết luận: **không có mục ❌**. Không tìm thấy lỗi làm mất tiền người dùng. Các điểm ⚠️ là hạn chế của thiết kế demo, cần nêu trong báo cáo.

## 1. Bảng tổng hợp theo contract

Các dòng là các mục ở ARCHITECTURE 8, thêm hai mục thường bị hỏi: "Phân quyền đúng 4.8" và "Chống mượn phiếu (flash loan) khi bỏ phiếu".

| Mục | TestToken | DEXToken | AMMPair | AMMRouter | StakingRewards | DEXGovernor + Timelock | DEXRegistry |
|---|---|---|---|---|---|---|---|
| Reentrancy (`ReentrancyGuard`, CEI, `SafeERC20`) | ➖ | ➖ | ✅ | ✅ | ✅ | ➖ | ➖ |
| Inflation attack (`MINIMUM_LIQUIDITY`) | ➖ | ➖ | ✅ | ✅ | ➖ | ➖ | ➖ |
| Kế toán theo số dư thực | ➖ | ➖ | ✅ | ✅ | ✅ | ➖ | ➖ |
| Sandwich/MEV (slippage + deadline) | ➖ | ➖ | ➖ | ⚠️ | ➖ | ➖ | ➖ |
| Đổi phí có trần `MAX_FEE_BPS = 1%` | ➖ | ➖ | ✅ | ✅ | ➖ | ✅ | ➖ |
| Non-custodial: không có hàm cho admin rút token | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| Phân quyền đúng 4.8 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ |
| Chống mượn phiếu khi bỏ phiếu | ➖ | ✅ | ➖ | ➖ | ➖ | ⚠️ | ➖ |
| Ví backend chỉ có `RECEIPT_ISSUER` | ➖ | ➖ | ➖ | ➖ | ➖ | ➖ | ✅ |
| Xác thực chữ ký, mã hóa | ➖ (backend, BE-21/BE-10) | | | | | | |

## 2. Chi tiết và bằng chứng

### 2.1 Reentrancy

| Contract | Kết quả | Bằng chứng |
|---|---|---|
| AMMPair | ✅ `mint`, `burn`, `swap` đều `nonReentrant`; không có flash-swap callback nên không có chỗ gọi ra ngoài theo ý người dùng. | `Security.t.sol`: `test_Pair_Swap_ReentrancyBlocked`, `test_Pair_Burn_ReentrancyBlocked` (token độc gọi ngược lại trong lúc chuyển → revert `ReentrancyGuardReentrantCall`). |
| AMMRouter | ✅ Không giữ tiền, không có trạng thái; mọi lệnh gọi đi vào Pair đã được khóa. Chỉ dùng `msg.sender` làm nguồn `transferFrom`, không có tham số `from` tùy ý. | `invariant_routerHoldsNothing`. |
| StakingRewards | ✅ `stake`, `withdraw`, `getReward`, `exit` đều `nonReentrant`; cập nhật số dư trước khi chuyển token; `exit` gọi hàm nội bộ. | `test_Staking_ReentrancyBlocked`: rút hai lần trong cùng một lệnh bị chặn, stake vẫn còn nguyên. |
| Còn lại | ➖ Không chuyển token của người khác ra ngoài theo dữ liệu người gọi. | |

### 2.2 Inflation attack (người nạp đầu)

✅ Lần mint đầu khóa vĩnh viễn 1.000 LP ở `0xdead`. Test `test_Pair_InflationAttack_Unprofitable` dựng đủ kịch bản:

1. kẻ tấn công nạp tối thiểu, chỉ nhận 1 LP;
2. tặng 10.000/10.000 token vào Pair rồi swap 1 wei để cập nhật reserve, làm 1 LP "rất đắt";
3. nạn nhân thêm 1.000/1.000 qua Router.

Kết quả: nạn nhân mất dưới 1% do làm tròn; kẻ tấn công **mất hơn 99%** số đã bỏ ra, vì 1000/1001 phần tiền tặng thuộc về LP bị khóa. Nếu nạn nhân thêm quá ít, `mint` revert `InsufficientLiquidityMinted` thay vì nhận 0 LP.

### 2.3 Kế toán theo số dư thực

✅ Pair tính lượng vào bằng `balanceOf − reserve` và kiểm tra k có phí, nên an toàn kể cả khi bị gọi thẳng không qua Router hoặc có người chuyển token thẳng vào Pair (`test_direct_donation_does_not_break_pair`, `invariant_reserveLeBalance`, `invariant_kNeverDecreasesAcrossSwaps`).
✅ Staking không dựa vào số dư LP mà theo dõi `_totalSupply`/`_balances`; số dư DEX khả dụng khi mở kỳ mới trừ phần đã hứa chưa trả (`test_Notify_DoesNotReuseUnclaimedRewards`, fuzz `testFuzz_TotalPaidLeFunded`).

### 2.4 Sandwich / MEV

⚠️ Router có `amountOutMin` / `amountAMin` / `amountBMin` và `deadline` (`test_swap_slippage_reverts`, `test_remove_slippage_reverts`, `test_add_expired`). Bảo vệ chỉ có tác dụng nếu **frontend tính min từ giá hiện tại trừ % slippage**. Gửi `amountOutMin = 0` thì giao dịch vẫn bị kẹp. Đây là hạn chế chung của AMM, nêu trong báo cáo.

### 2.5 Đổi phí

✅ `setFee` chỉ `FEE_SETTER_ROLE` (Timelock) và revert `FeeTooHigh` nếu > 100 bps (`test_setFee_above_max_reverts`). Đề xuất 150 bps qua governance → execute revert (`test_FeeAboveCap_ExecuteReverts`); gọi `setFee` trực tiếp không qua Timelock → revert (`test_SetFee_Direct_RevertWhen_NotTimelock`). Phí mới áp dụng ngay cho swap sau đó (`test_swap_uses_current_fee_from_pair`).

### 2.6 Non-custodial: các hàm có đặc quyền

Đã đọc toàn bộ hàm `external`/`public` có kiểm tra quyền. **Không có hàm nào chuyển LP, TKA/TKB hay DEX của người dùng cho admin.**

| Contract | Hàm có đặc quyền | Ai giữ sau seed | Có lấy được tiền người dùng? |
|---|---|---|---|
| TestToken | `mint` | Không ai (renounce) | Không, chỉ tạo token mới. |
| DEXToken | (không có) | | |
| AMMPair | `setFee`, `grantRole`/`revokeRole` | Timelock | Không. Admin chỉ cấp được `FEE_SETTER`, phí vẫn bị trần 1%. |
| AMMRouter | (không có) | | |
| StakingRewards | `notifyRewardAmount`, `grantRole`/`revokeRole` | Timelock | Không. Chỉ mở kỳ thưởng bằng DEX đã có trong contract (`test_NoAdminWithdrawFunction`). |
| DEXRegistry | `setTokenList`, `attachReceipt`, quản lý role | Ví #0, ví backend #5 | Không giữ tài sản. |
| Timelock | `schedule`/`execute`… | Governor đề xuất, ai cũng execute được | ⚠️ Timelock giữ 300.000 DEX kho bạc; proposal thắng phiếu có thể chi kho bạc. Đây là tiền kho bạc, không phải tiền người dùng. |

Phân quyền thực tế sau deploy + seed được kiểm tra chính xác bằng `test_RoleTable_ExactHolders` (Deploy.t.sol), in được bằng `forge script Roles.s.sol`.

### 2.7 Governance

- ✅ **Chống mượn phiếu:** phiếu đọc tại block snapshot bằng checkpoint của ERC20Votes, nên nhận token **sau** snapshot rồi vote thì trọng số = 0 (`test_Governance_VotesAfterSnapshot_DoNotCount`).
- ⚠️ **Cửa sổ `votingDelay = 1` block:** token nhận và delegate **tới hết block snapshot** (propose + 1) vẫn được tính (`test_Governance_VotesUpToSnapshot_Count`). Trên Sepolia, người thấy proposal chỉ có khoảng 12 giây để gom phiếu. Bản production nên dùng `votingDelay` dài (ví dụ 1 ngày).
- ⚠️ **Quorum thấp so với ví demo:** quorum 4% = 40.000 DEX, trong khi mỗi ví demo giữ 100.000 DEX, nên một ví có thể tự thông qua đề xuất nếu không ai phản đối. Chấp nhận cho demo; trần phí 1% và Timelock giới hạn thiệt hại.
- ⚠️ **Chặn trước đề xuất (front-run):** `proposalId` không phụ thuộc người đề xuất. Ai thấy giao dịch `propose` đang chờ có thể gửi trước cùng nội dung, rồi hủy khi còn Pending, khiến đề xuất thật bị chặn. OZ v5 hỗ trợ thêm hậu tố `#proposer=0x<địa chỉ>` vào cuối description để chỉ đúng ví đó tạo được. **Đề xuất cho FE-21:** thêm hậu tố này khi tạo proposal (cần Lead đồng ý vì đổi định dạng description ở 4.6).

### 2.8 DEXRegistry và ví backend

- ✅ `attachReceipt` chỉ `RECEIPT_ISSUER_ROLE` (ví #5), không ghi đè (`ReceiptExists`), CID không rỗng (`DEXRegistry.t.sol`). Cấp rồi thu hồi role thì mất quyền ngay.
- ✅ Listener backend đọc `SwapExecuted` bằng `router.events.SwapExecuted().get_logs(...)`, tức là chỉ lấy event của **đúng địa chỉ Router**. Contract khác phát event giả cùng chữ ký sẽ bị bỏ qua.
- ⚠️ Admin của Registry là ví #0 (EOA), không phải Timelock, để demo cấp/thu hồi `AUDITOR_ROLE` trong vài giây (ghi chú ở 4.8).
- ➖ Swap gọi thẳng vào Pair (không qua Router) không phát `SwapExecuted`, nên không có biên lai. Đúng thiết kế: biên lai chỉ cho giao dịch qua sàn.

## 3. Đọc chéo AMMPair / AMMRouter dưới góc nhìn kẻ tấn công

Câu hỏi: "nếu tôi là kẻ tấn công thì gọi hàm nào theo thứ tự nào?"

| # | Kịch bản thử | Kết quả |
|---|---|---|
| 1 | Swap đòi ra nhiều hơn công thức cho phép | Revert `KInvariant` (`test_swap_greedy_reverts_k`, `test_swap_k_boundary_exact_passes_one_more_reverts`). |
| 2 | Swap không gửi gì vào | Revert `InsufficientInputAmount`. |
| 3 | Swap rút cạn reserve | Revert `InsufficientLiquidity` khi `amountOut >= reserve`. |
| 4 | Swap với `to` là chính token để làm lệch số dư | Revert `InvalidTo`. |
| 5 | Swap với `to` là chính Pair | Lượng ra quay lại Pair, k-check có phí thất bại → revert. |
| 6 | Re-enter `swap`/`burn` qua token có hook | Revert `ReentrancyGuardReentrantCall` (mục 2.1). |
| 7 | Inflation attack khi pool rỗng | Không có lời (mục 2.2). |
| 8 | Tặng token vào Pair rồi `mint`/`swap` để hưởng | Người gọi kế tiếp hưởng phần tặng, kẻ tặng chỉ mất tiền. Pair không có `skim`/`sync` như Uniswap; chấp nhận. |
| 9 | Gửi LP thẳng vào Pair rồi để người khác `removeLiquidity` | `burn` đốt toàn bộ LP Pair đang giữ, nên người gọi `removeLiquidity` kế tiếp nhận luôn phần LP gửi nhầm. Giống Uniswap V2; chỉ ảnh hưởng người tự gửi nhầm. |
| 10 | Tràn số trong k-check | `balance × 10000` bình phương chỉ tràn khi số dư mỗi token cỡ 10^34 wei (10^16 token). Solidity 0.8 revert khi tràn; TKA/TKB không thể đạt tới mức này. |

**Nhận xét gửi Sơn (không chặn merge):**

- `AMMPair` constructor không kiểm tra token 0 / trùng nhau. SC-10 đã quyết định để script deploy kiểm tra, và `Deploy.s.sol` có `require`. Đồng ý giữ nguyên.
- `forge lint` báo `missing-events-arithmetic` ở `setFee` là cảnh báo sai: `FeeUpdated` được emit ngay trước khi gán.
- Gợi ý (nếu còn thời gian, sau cổng 01/12): thêm `sync()` cho Pair để xử lý token bị gửi thẳng vào. Không bắt buộc.

## 4. Cảnh báo `forge lint` còn lại trong `src/`

| Cảnh báo | Vị trí | Đánh giá |
|---|---|---|
| `reentrancy-events` | AMMPair (2), AMMRouter (1), StakingRewards (4) | Chấp nhận: các hàm đã `nonReentrant`, token là TKA/TKB/LP/DEX của hệ thống. Ở Staking, `emit` đã đặt trước lệnh chuyển token khi có thể. |
| `block-timestamp` | TestToken (cooldown 24h), AMMRouter (deadline), StakingRewards (kỳ thưởng) | Chấp nhận: validator chỉ lệch được vài giây, không đáng kể so với 24h / deadline / 30 ngày. |
| `divide-before-multiply` | StakingRewards `notifyRewardAmount` | Cố ý: `rate = reward / duration` làm tròn xuống, rồi `rate × duration` là số thật sự trả được (≤ reward). |
| `missing-zero-check` | AMMPair constructor | Script deploy kiểm tra (xem trên). |
| `missing-events-arithmetic` | AMMPair `setFee` | Cảnh báo sai (event đã có). |
| `unsafe-typecast` | DEXRegistry `uint64(block.timestamp)` | An toàn: `uint64` đủ tới năm ~584 tỷ. |

## 5. Hạn chế đã chấp nhận (đưa vào báo cáo)

1. Slippage chỉ bảo vệ khi frontend đặt min hợp lý; sandwich vẫn có thể xảy ra.
2. Staking: thời gian không ai stake thì phần thưởng tương ứng nằm lại trong contract, không ai nhận được (ARCHITECTURE 4.5).
3. Governance: `votingDelay` 1 block, quorum 4% nhỏ hơn số dư một ví demo, `minDelay` của Timelock 60–120 giây chỉ mang tính tượng trưng.
4. Có thể chặn trước đề xuất nếu description không có hậu tố `#proposer=`.
5. Admin Registry là EOA; production nên chuyển cho Timelock.
6. Faucet TKA/TKB không giới hạn tổng cung (mỗi ví 1.000/24h). Chỉ là token thử nghiệm.

## 6. NatSpec

- Mọi hàm public/external do nhóm viết có `@notice`. SC-22 bổ sung `@param`/`@return` trong các interface (`IAMMPair`, `IAMMRouter`, `IStakingRewards`, `IDEXRegistry`, `ITestToken`), hai view của `StakingRewards`, và `@inheritdoc IGovernor` cho ba hàm override của `DEXGovernor`. Contract implement interface tự kế thừa NatSpec.
- Không thêm `@return` cho getter tự sinh từ biến `public` và hằng role: `@notice` đã mô tả giá trị trả về.
- Hàm kế thừa từ OpenZeppelin (`balanceOf`, `DEFAULT_ADMIN_ROLE`, `BALLOT_TYPEHASH`…) giữ nguyên tài liệu của thư viện.
