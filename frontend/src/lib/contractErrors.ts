import { BaseError, ContractFunctionRevertedError, UserRejectedRequestError } from 'viem'

const messages: Record<string, string> = {
  AccessControlUnauthorizedAccount: 'Ví này không có quyền thực hiện thao tác.',
  EmptyCID: 'Mã CID không được để trống.',
  ERC20InsufficientAllowance: 'Chưa cấp đủ quyền sử dụng token.',
  ERC20InsufficientBalance: 'Số dư token không đủ.',
  Expired: 'Giao dịch đã hết hạn. Hãy thử lại.',
  FaucetCooldown: 'Chưa hết thời gian chờ nhận token từ faucet.',
  FeeTooHigh: 'Mức phí vượt giới hạn cho phép.',
  InsufficientAAmount: 'Lượng TKA thấp hơn mức tối thiểu.',
  InsufficientBAmount: 'Lượng TKB thấp hơn mức tối thiểu.',
  InsufficientLiquidity: 'Pool không đủ thanh khoản.',
  InsufficientLiquidityBurned: 'Số LP quá nhỏ để rút thanh khoản.',
  InsufficientLiquidityMinted: 'Lượng token quá nhỏ để tạo LP.',
  InsufficientOutput: 'Giá đã thay đổi vượt mức trượt giá cho phép.',
  InsufficientStake: 'Lượng LP đã stake không đủ.',
  InvalidToken: 'Token không được hỗ trợ.',
  ReceiptExists: 'Giao dịch này đã có biên lai.',
  ZeroAmount: 'Số lượng phải lớn hơn 0.',
}

export function describeContractError(error: unknown, fallback: string): string {
  if (!(error instanceof BaseError)) return fallback

  const rejected = error.walk((cause) => cause instanceof UserRejectedRequestError)
  if (rejected instanceof UserRejectedRequestError) {
    return 'Bạn đã từ chối yêu cầu ký trong ví.'
  }

  const reverted = error.walk((cause) => cause instanceof ContractFunctionRevertedError)
  const name = reverted instanceof ContractFunctionRevertedError ? reverted.data?.errorName : undefined
  return name && Object.hasOwn(messages, name) ? messages[name] : fallback
}
