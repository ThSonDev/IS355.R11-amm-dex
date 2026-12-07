# Sepolia: ví, faucet, link minh chứng

> Chỉ ghi địa chỉ công khai và link Etherscan. **Không bao giờ ghi private key.**

## Ví dev

| Vai trò | Địa chỉ | Ghi chú |
|---|---|---|
| Deployer | [`0x2896f8c185129cE5A21406e4C61EF0c40D6BF45f`](https://sepolia.etherscan.io/address/0x2896f8c185129cE5A21406e4C61EF0c40D6BF45f) | 1,055 ETH (kiểm tra 15/11) |
| Backend | (chưa tạo) | Chuyển ~0,1 ETH từ Deployer khi có |

## Faucet đã dùng

| Ngày | Faucet | Nhận | Điều kiện |
|---|---|---|---|
| 13/11 | Google Cloud Web3 Faucet | 0,05 ETH | Đăng nhập Google, 1 lần/ngày |
| 13/11 | Sepolia PoW Faucet (đào trong trình duyệt) | 1,005 ETH | Không cần tài khoản; để tab chạy |

Ước lượng: chưa đo (`forge test --gas-report` khi có contract). Số dư hiện tại vượt xa mức ước tính ban đầu 0,2 ETH × 2.

## Contract đã deploy (DV-21)

<!-- contracts:start -->
| Contract | Địa chỉ (Etherscan, tab Code) |
|---|---|
| AMMPair | [`0x9312F86fD6bFb69525ABa2Ce2aC3e70dC0b788f2`](https://sepolia.etherscan.io/address/0x9312F86fD6bFb69525ABa2Ce2aC3e70dC0b788f2#code) |
| AMMRouter | [`0x2b4c1227e22b16C23B21428A500350eb2d1D1F97`](https://sepolia.etherscan.io/address/0x2b4c1227e22b16C23B21428A500350eb2d1D1F97#code) |
| DEXGovernor | [`0x50f93c7aBe5cC02bF1577085804C79225D24040A`](https://sepolia.etherscan.io/address/0x50f93c7aBe5cC02bF1577085804C79225D24040A#code) |
| DEXRegistry | [`0x3802192ED532D60375c1AdC4849f1E49a78bc3AD`](https://sepolia.etherscan.io/address/0x3802192ED532D60375c1AdC4849f1E49a78bc3AD#code) |
| DEXToken | [`0xad67EAddAc2BDb4B2b535d83970c823D583eB69f`](https://sepolia.etherscan.io/address/0xad67EAddAc2BDb4B2b535d83970c823D583eB69f#code) |
| StakingRewards | [`0x13F1b47221e78B2BFC7f12Eb99Eb28959D60c0CC`](https://sepolia.etherscan.io/address/0x13F1b47221e78B2BFC7f12Eb99Eb28959D60c0CC#code) |
| Timelock | [`0x37876CFEBeBE05066bc54399cccCf4Ee0Ad8FbB9`](https://sepolia.etherscan.io/address/0x37876CFEBeBE05066bc54399cccCf4Ee0Ad8FbB9#code) |
| TokenA | [`0x8eBFDBa48A65EA5e4C5D8169eFa15B9BeA75fC08`](https://sepolia.etherscan.io/address/0x8eBFDBa48A65EA5e4C5D8169eFa15B9BeA75fC08#code) |
| TokenB | [`0x41017421402887472BD4C928e8c05522a204890b`](https://sepolia.etherscan.io/address/0x41017421402887472BD4C928e8c05522a204890b#code) |

Block deploy: 12277309 · commit `38ab562`
<!-- contracts:end -->

## Giao dịch kiểm thử trên Sepolia (QA-31, 08/12)

Ví kiểm thử [`0xd27D5Db94a9ac517dfF9d73B7AD77195D28A6932`](https://sepolia.etherscan.io/address/0xd27D5Db94a9ac517dfF9d73B7AD77195D28A6932), thao tác qua giao diện DApp + ví trình duyệt. Tất cả trạng thái Success. Các giao dịch `approve` không liệt kê.

| # | Nghiệp vụ | Hàm | Block | Giao dịch |
|---|---|---|---|---|
| 1 | Faucet TKA | `TokenA.faucet()` | 12290534 | [`0x81bf5c07…96149a`](https://sepolia.etherscan.io/tx/0x81bf5c071554437b88d584e7915b0453b8c5ece2cfe3e426afa2761d9496149a) |
| 2 | Faucet TKB | `TokenB.faucet()` | 12290537 | [`0x3aba125d…17320f`](https://sepolia.etherscan.io/tx/0x3aba125d2297123a1d77a0fff5b072817b5f3bb13c003884880d9ce27417320f) |
| 3 | Nạp thanh khoản 100 TKA | `AMMRouter.addLiquidity` | 12290588 | [`0x47afa17a…63c4d1`](https://sepolia.etherscan.io/tx/0x47afa17a41f7d5184b09ce24867c9f339480025e880eccef664ad3c9e763c4d1) |
| 4 | Swap 10 TKA → TKB | `AMMRouter.swapTokens` | 12290612 | [`0x5ead0761…a68888`](https://sepolia.etherscan.io/tx/0x5ead07619317e89b73a270ab986950cac53f00ea72e39527c970984a9ea68888) |
| 5 | Stake LP | `StakingRewards.stake` | 12290618 | [`0xb2986318…4d6067`](https://sepolia.etherscan.io/tx/0xb29863186dd96730f314bee8e191cf1f4399b6aae1a4911e17e5cce2c54d6067) |
| 6 | Nhận thưởng DEX | `StakingRewards.getReward` | 12290626 | [`0xccc104a7…e3403e`](https://sepolia.etherscan.io/tx/0xccc104a7bb5de17044f6a06825b66390db5b2f6b2bd3cc5d063f7241a5e3403e) |
| 7 | Rút khỏi farm | `StakingRewards.exit` | 12290629 | [`0x309e3da1…1c6e3c`](https://sepolia.etherscan.io/tx/0x309e3da1e3b6edb7823f6c4ded777edf41417b3e54b58931c1c1cc6d531c6e3c) |
| 8 | Rút 50% thanh khoản | `AMMRouter.removeLiquidity` | 12290632 | [`0xd8ceda7a…44cd8f`](https://sepolia.etherscan.io/tx/0xd8ceda7a95345d915123badb985f992453614500394af0b884973b2d4344cd8f) |
