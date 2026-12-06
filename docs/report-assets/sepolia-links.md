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
