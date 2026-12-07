import { ConnectButton } from '@rainbow-me/rainbowkit'
import { useAccount } from 'wagmi'
import { SwapPage } from './swap/SwapPage.tsx'
import { walletConfig } from './wallet.ts'
import { FaucetMenu } from './faucet/FaucetMenu.tsx'
import { PoolPage } from './pool/PoolPage.tsx'
import { GovernancePage } from './governance/GovernancePage.tsx'
import { HistoryPage } from './history/HistoryPage.tsx'
import './App.css'

const pages = [
  { path: '/swap', title: 'Swap' },
  { path: '/pool', title: 'Pool', description: 'Manage liquidity and view pool activity.' },
  { path: '/governance', title: 'Governance', description: 'View and vote on fee proposals.' },
  { path: '/history', title: 'History', description: 'View your swaps and trade receipts.' },
]

function App() {
  const { address, chainId, isConnected } = useAccount()
  const wrongNetwork = isConnected && !walletConfig.chains.some((chain) => chain.id === chainId)
  const path = window.location.pathname.replace(/\/+$/, '') || '/swap'
  const page = pages.find((entry) => entry.path === path)

  return (
    <>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header">
        <div className="header-inner">
          <a className="brand" href="/" aria-label="AMM DEX home">
            <img src="/favicon.svg" width="32" height="32" alt="" />
            AMM DEX
          </a>
          <nav className="site-nav" aria-label="Main navigation">
            {pages.map((entry) => (
              <a
                key={entry.path}
                href={entry.path}
                aria-current={entry.path === page?.path ? 'page' : undefined}
              >
                {entry.title}
              </a>
            ))}
          </nav>
          <div className="wallet-controls">
            <FaucetMenu />
            <ConnectButton accountStatus="address" chainStatus="name" showBalance={false} />
          </div>
        </div>
        <div role="status">
          {wrongNetwork && (
            <p className="network-warning">
              Unsupported network{chainId === undefined ? '' : ` (chain ID ${chainId})`}. Switch to Anvil or Sepolia to use the DEX.
            </p>
          )}
        </div>
      </header>

      <main className={page?.path === '/swap' ? 'main-content swap-main' : 'main-content'} id="main-content" tabIndex={-1}>
        {page?.path === '/swap' ? (
          <>
            <h1 className="swap-heading">Swap</h1>
            <SwapPage key={`${chainId ?? ''}:${address ?? ''}`} />
          </>
        ) : page?.path === '/pool' ? (
          <>
            <section className="page-panel" aria-labelledby="page-title">
              <h1 id="page-title">{page.title}</h1>
            </section>
            <div className="pool-page"><PoolPage /></div>
          </>
        ) : page?.path === '/governance' ? (
          <>
            <section className="page-panel" aria-labelledby="page-title">
              <h1 id="page-title">{page.title}</h1>
            </section>
            <div className="governance-page"><GovernancePage /></div>
          </>
        ) : page?.path === '/history' ? (
          <>
            <section className="page-panel" aria-labelledby="page-title">
              <h1 id="page-title">{page.title}</h1>
            </section>
            <div className="pool-page"><HistoryPage /></div>
          </>
        ) : (
          <section className="page-panel" aria-labelledby="page-title">
            <h1 id="page-title">{page?.title ?? 'Page not found'}</h1>
            {page ? <p>{page.description}</p> : <p><a href="/swap">Go to Swap</a></p>}
          </section>
        )}
      </main>
    </>
  )
}

export default App
