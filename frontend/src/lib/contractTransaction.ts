import type { Address, Hash } from 'viem'
import { waitForTransactionReceipt } from 'viem/actions'
import type { Config } from 'wagmi'
import { getAccount, getBytecode, simulateContract, writeContract } from 'wagmi/actions'
import { describeContractError } from './contractErrors.ts'
import { getContract, getDeployment } from './deployments.ts'

export type ContractTransaction = {
  contract: string
  functionName: string
  args?: readonly unknown[]
  value?: bigint
  chainId?: number
  account?: Address
}

export type SubmittedTransaction = { hash: Hash; chainId: number }
export type TransactionUpdate =
  | { phase: 'simulating' | 'signature' }
  | ({ phase: 'pending' | 'success' } & SubmittedTransaction)
  | ({ phase: 'error'; message: string } & Partial<SubmittedTransaction>)

class TransactionError extends Error {}

export async function executeContractTransaction(
  config: Config,
  transaction: ContractTransaction,
  report: (update: TransactionUpdate) => void,
  onBroadcast?: (submitted: SubmittedTransaction) => void,
) {
  let submitted: SubmittedTransaction | undefined
  let fallback = 'Không thể mô phỏng giao dịch. Hãy kiểm tra dữ liệu và kết nối RPC.'
  function notifyBroadcast(value: SubmittedTransaction) {
    if (onBroadcast) void Promise.resolve().then(() => onBroadcast(value)).catch(() => {})
  }

  try {
    report({ phase: 'simulating' })
    const { address: account, chainId, connector } = getAccount(config)
    if (!account || chainId === undefined || !connector) {
      throw new TransactionError('Hãy kết nối ví trước khi gửi giao dịch.')
    }
    if (
      (transaction.chainId !== undefined && transaction.chainId !== chainId)
      || (transaction.account !== undefined && transaction.account !== account)
    ) {
      throw new TransactionError('Ví hoặc mạng đã thay đổi. Hãy kiểm tra lại trước khi gửi.')
    }
    const deployment = getDeployment(chainId)
    if (deployment.status !== 'ready') throw new TransactionError(deployment.message)
    const contract = getContract(deployment.deployment, transaction.contract)
    if (!contract) {
      throw new TransactionError(`Không tìm thấy contract ${transaction.contract} trên mạng này.`)
    }
    const code = await getBytecode(config, { address: contract.address, chainId })
    if (!code || code === '0x') {
      throw new TransactionError('Địa chỉ này chưa có contract. Hãy kiểm tra dữ liệu triển khai.')
    }
    const call = {
      ...contract,
      account,
      chainId,
      functionName: transaction.functionName,
      args: transaction.args,
      value: transaction.value,
    }
    const { request } = await simulateContract(config, call)

    const currentAccount = getAccount(config)
    if (
      currentAccount.address !== account
      || currentAccount.chainId !== chainId
      || currentAccount.connector?.uid !== connector.uid
    ) {
      throw new TransactionError('Ví hoặc mạng đã thay đổi. Hãy kiểm tra lại trước khi gửi.')
    }
    fallback = 'Không thể gửi giao dịch qua ví.'
    report({ phase: 'signature' })
    const hash = await writeContract(config, { ...request, account, chainId, connector })

    submitted = { hash, chainId }
    fallback = 'Chưa xác nhận được giao dịch. Hãy kiểm tra mã giao dịch trước khi gửi lại.'
    report({ phase: 'pending', ...submitted })
    notifyBroadcast(submitted)
    let replacementError: string | undefined
    const receipt = await waitForTransactionReceipt(config.getClient({ chainId }), {
      hash,
      timeout: 120_000,
      onReplaced({ reason, transaction }) {
        submitted = { hash: transaction.hash, chainId }
        if (reason === 'cancelled') replacementError = 'Giao dịch đã bị hủy trong ví.'
        if (reason === 'replaced') replacementError = 'Giao dịch đã được thay thế trong ví.'
        report({ phase: 'pending', ...submitted })
        if (reason === 'repriced') notifyBroadcast(submitted)
      },
    })
    submitted = { hash: receipt.transactionHash, chainId }
    if (replacementError) throw new TransactionError(replacementError)
    if (receipt.status !== 'success') {
      const message = 'Giao dịch thất bại trên blockchain.'
      // A receipt gives the status. Replaying against the mined block can reveal a contract error.
      let detail = message
      if (transaction.functionName === 'swapTokens') {
        try {
          await simulateContract(config, { ...call, blockNumber: receipt.blockNumber })
        } catch (error) {
          detail = describeContractError(error, message)
        }
      }
      throw new TransactionError(detail)
    }
    report({ phase: 'success', ...submitted })
    return receipt
  } catch (error) {
    const message = error instanceof TransactionError ? error.message : describeContractError(error, fallback)
    report({ phase: 'error', ...submitted, message })
    throw new Error(message, { cause: error })
  }
}
