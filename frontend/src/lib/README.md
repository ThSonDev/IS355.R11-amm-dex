# FE-10 · Shared contract helpers

Start `bash scripts/dev.sh` from the repo root before starting Vite. This generates `deployments/anvil.json` for chain 31337. Chain 11155111 uses `deployments/sepolia.json` when it becomes available. Restart Vite after adding a manifest if the running server has yet to pick it up. Generate the relevant manifest before building for a deployed environment.

`deployments/example.json` documents the schema and uses placeholder addresses. Live reads and writes use the chain-specific manifest. A missing, invalid, or unsupported deployment produces a status that the page can display. See [the exporter setup](../../../docs/SETUP.md#deploymentschainjson).

## Lookup and reads

```tsx
import { getContract } from './lib/deployments.ts'
import { formatTokenAmount } from './lib/tokenAmounts.ts'
import { useTokenAllowance, useTokenBalance } from './lib/useToken.ts'

// Inside a component under WagmiProvider.
const { deployment, balance } = useTokenBalance('TokenA')
const router = deployment.status === 'ready'
  ? getContract(deployment.deployment, 'AMMRouter')
  : undefined
const { allowance } = useTokenAllowance('TokenA', router?.address)

const displayBalance = balance.data === undefined ? '…' : formatTokenAmount(balance.data)
```

The hooks return wagmi query results scoped to the connected chain and address. Allowance also uses the spender address. Use `getDeployment(chainId)` and `getContract(deployment, name)` for custom reads and event queries. Use labels such as `TokenA`, `TokenB`, `AMMPair`, and `AMMRouter` from the export. The manifest also exposes `deployBlock` for event history.

Keep token amounts as `bigint`. `parseTokenAmount('0.000000000000000001')` returns `1n` and `formatTokenAmount(1n)` returns the same decimal string. The default is 18 decimals. Pass the actual token decimals for other assets. Input uses a dot as the decimal separator and rejects excess precision.

## Writes and feedback

```tsx
import { useContractTransaction } from './lib/useContractTransaction.ts'
import { parseTokenAmount } from './lib/tokenAmounts.ts'

// Inside a component under TransactionToastProvider.
const transaction = useContractTransaction()

function approveTokenA(routerAddress: `0x${string}`, amount: string) {
  transaction.mutate({
    label: 'Duyệt TKA',
    contract: 'TokenA',
    functionName: 'approve',
    args: [routerAddress, parseTokenAmount(amount)],
  })
}
```

Call this from a user action and disable its button while `transaction.isPending`. Catch invalid input at the form. Use `mutateAsync()` if the page needs the receipt before taking another action. The helper checks deployment and bytecode, simulates with the connected account, requests a signature, and waits on the submitted chain. A successful write refetches active wagmi contract reads. Toasts include a Sepolia explorer link or the full hash on Anvil.

Common simulation reverts and wallet rejection get Vietnamese messages. If confirmation times out after sending, the toast retains the hash so the user can check the transaction before retrying.

## Local smoke check

Open `/swap`, connect a local wallet on Anvil, and check the TKA balance in the token form. Compare it with a direct `TokenA.balanceOf(wallet)` call using the address in `deployments/anvil.json`. Switching accounts changes the query, and disconnecting shows the connect prompt.
