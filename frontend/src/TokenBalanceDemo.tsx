import { formatTokenAmount } from './lib/tokenAmounts.ts'
import { useTokenBalance } from './lib/useToken.ts'

export function TokenBalanceDemo() {
  const { account, deployment, token, balance } = useTokenBalance('TokenA')
  let message = 'Connect a wallet to read its TKA balance.'

  if (account.isConnecting || account.isReconnecting) {
    message = 'Connecting to your wallet…'
  } else if (account.isConnected) {
    if (deployment.status !== 'ready') {
      message = deployment.message
    } else if (!token) {
      message = 'TokenA is missing from this deployment.'
    } else if (balance.isError) {
      message = 'Could not read the TKA balance. Check the RPC connection and deployment.'
    } else {
      message = balance.data === undefined
        ? 'Reading TKA balance…'
        : `${formatTokenAmount(balance.data)} TKA`
    }
  }

  return (
    <section className="token-demo" aria-labelledby="token-demo-title">
      <h2 id="token-demo-title">TKA balance</h2>
      <p role="status">{message}</p>
    </section>
  )
}
