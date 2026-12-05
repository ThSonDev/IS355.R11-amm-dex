import { formatUnits, maxUint256, parseUnits } from 'viem'

function checkDecimals(decimals: number) {
  if (!Number.isInteger(decimals) || decimals < 0 || decimals > 255) {
    throw new RangeError('Số chữ số thập phân của token không hợp lệ.')
  }
}

export function parseTokenAmount(input: string, decimals = 18): bigint {
  checkDecimals(decimals)
  const amount = input.trim()
  if (!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(amount)) {
    throw new TypeError('Hãy nhập số lượng token hợp lệ.')
  }
  if ((amount.split('.')[1]?.length ?? 0) > decimals) {
    throw new RangeError(`Token chỉ hỗ trợ tối đa ${decimals} chữ số thập phân.`)
  }
  const units = parseUnits(amount, decimals)
  if (units > maxUint256) {
    throw new RangeError('Số lượng vượt giới hạn của token.')
  }
  return units
}

export function formatTokenAmount(amount: bigint, decimals = 18): string {
  checkDecimals(decimals)
  return formatUnits(amount, decimals)
}
