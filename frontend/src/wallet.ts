import { connectorsForWallets } from '@rainbow-me/rainbowkit'
import { injectedWallet } from '@rainbow-me/rainbowkit/wallets'
import { createConfig, http } from 'wagmi'
import { anvil, sepolia } from 'wagmi/chains'

const connectors = connectorsForWallets(
  [{ groupName: 'Browser extension', wallets: [injectedWallet] }],
  {
    appName: 'AMM DEX',
    // RainbowKit requires this option. The injected connector does not use it.
    projectId: 'injected-only',
  },
)

export const walletConfig = createConfig({
  chains: [anvil, sepolia],
  connectors,
  multiInjectedProviderDiscovery: false,
  transports: {
    [anvil.id]: http(),
    // viem's default Sepolia RPC (thirdweb) answers 429 to browser bursts; publicnode prunes old logs.
    [sepolia.id]: http('https://sepolia.gateway.tenderly.co'),
  },
})
