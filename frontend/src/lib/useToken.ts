import { erc20Abi } from 'viem'
import type { Address } from 'viem'
import { useAccount, useReadContract } from 'wagmi'
import { getContract, getDeployment } from './deployments.ts'

function useToken(tokenName: string) {
  const account = useAccount()
  const deployment = getDeployment(account.chainId)
  const token = deployment.status === 'ready'
    ? getContract(deployment.deployment, tokenName)
    : undefined
  return { account, deployment, token }
}

export function useTokenBalance(tokenName: string) {
  const { account, deployment, token } = useToken(tokenName)
  const balance = useReadContract({
    abi: erc20Abi,
    functionName: 'balanceOf',
    address: token?.address,
    chainId: account.chain?.id,
    args: account.address ? [account.address] : undefined,
    query: { enabled: account.isConnected && Boolean(token && account.address) },
  })
  return { account, deployment, token, balance }
}

export function useTokenAllowance(tokenName: string, spender: Address | undefined) {
  const { account, deployment, token } = useToken(tokenName)
  const allowance = useReadContract({
    abi: erc20Abi,
    functionName: 'allowance',
    address: token?.address,
    chainId: account.chain?.id,
    args: account.address && spender ? [account.address, spender] : undefined,
    query: { enabled: account.isConnected && Boolean(token && account.address && spender) },
  })
  return { account, deployment, token, allowance }
}
