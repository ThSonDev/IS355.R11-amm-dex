import { useState } from 'react'
import { parseAbi, zeroAddress } from 'viem'
import type { Address } from 'viem'
import { useAccount, useBlock, useReadContracts } from 'wagmi'
import { getContractRevertData } from '../lib/contractErrors.ts'
import { getContract, getDeployment } from '../lib/deployments.ts'
import type { Deployment } from '../lib/deployments.ts'
import { formatTokenAmount } from '../lib/tokenAmounts.ts'
import { useContractTransaction } from '../lib/useContractTransaction.ts'
import './FaucetMenu.css'

const tokens = [
  { name: 'TokenA', symbol: 'TKA' },
  { name: 'TokenB', symbol: 'TKB' },
] as const
type FaucetToken = (typeof tokens)[number]

const faucetReadAbi = parseAbi([
  'function FAUCET_AMOUNT() view returns (uint256)',
  'function FAUCET_COOLDOWN() view returns (uint256)',
  'function lastClaimedAt(address wallet) view returns (uint256)',
])

function formatWait(seconds: bigint) {
  const hours = seconds / 3600n
  const minutes = seconds % 3600n / 60n
  const remainder = seconds % 60n
  return [
    hours > 0n ? `${hours} giờ` : '',
    minutes > 0n ? `${minutes} phút` : '',
    remainder > 0n ? `${remainder} giây` : '',
  ].filter(Boolean).join(' ')
}

export function FaucetMenu() {
  const account = useAccount()
  const deployment = getDeployment(account.chainId)
  const [open, setOpen] = useState(false)

  return (
    <details
      className="faucet-menu"
      onToggle={(event) => setOpen(event.currentTarget.open)}
      onKeyDown={(event) => {
        if (event.key !== 'Escape' || !event.currentTarget.open) return
        event.currentTarget.open = false
        event.currentTarget.querySelector('summary')?.focus()
      }}
    >
      <summary>Faucet</summary>
      <div className="faucet-panel">
        {account.isConnecting || account.isReconnecting ? (
          <p role="status">Connecting to your wallet…</p>
        ) : !account.isConnected || !account.address ? (
          <p role="status">Connect your wallet to claim test tokens.</p>
        ) : deployment.status === 'unsupported' ? (
          <p role="status">Switch to Anvil or Sepolia to claim test tokens.</p>
        ) : deployment.status !== 'ready' ? (
          <p role="status" lang="vi">{deployment.message}</p>
        ) : (
          <FaucetClaims
            key={`${deployment.deployment.chainId}:${account.address}`}
            deployment={deployment.deployment}
            address={account.address}
            open={open}
          />
        )}
      </div>
    </details>
  )
}

function FaucetClaims({ deployment, address, open }: { deployment: Deployment; address: Address; open: boolean }) {
  const block = useBlock({ chainId: deployment.chainId, watch: true, query: { enabled: open } })
  const transaction = useContractTransaction()
  const [claiming, setClaiming] = useState<FaucetToken['name']>()

  async function claim(token: FaucetToken, refresh: () => Promise<unknown>) {
    setClaiming(token.name)
    try {
      await transaction.mutateAsync({
        label: `Claim ${token.symbol}`,
        contract: token.name,
        functionName: 'faucet',
        chainId: deployment.chainId,
        account: address,
      })
    } finally {
      try {
        await Promise.all([refresh(), block.refetch()])
      } finally {
        setClaiming(undefined)
      }
    }
  }

  const clock = block.isError ? undefined : block.data?.timestamp
  return (
    <>
      {block.isError && (
        <div className="faucet-clock-error">
          <p role="status">Could not read the network clock.</p>
          <button type="button" onClick={() => { void block.refetch() }}>Retry</button>
        </div>
      )}
      <ul className="faucet-options">
        {tokens.map((token) => (
          <FaucetOption
            key={token.name}
            token={token}
            contractAddress={getContract(deployment, token.name)?.address}
            chainId={deployment.chainId}
            address={address}
            clock={clock}
            open={open}
            claiming={claiming}
            claim={claim}
          />
        ))}
      </ul>
    </>
  )
}

function FaucetOption({
  token, contractAddress, chainId, address, clock, open, claiming, claim,
}: {
  token: FaucetToken
  contractAddress: Address | undefined
  chainId: number
  address: Address
  clock: bigint | undefined
  open: boolean
  claiming: FaucetToken['name'] | undefined
  claim: (token: FaucetToken, refresh: () => Promise<unknown>) => Promise<void>
}) {
  const [rejectedUntil, setRejectedUntil] = useState(0n)
  const base = { address: contractAddress ?? zeroAddress, chainId, abi: faucetReadAbi }
  const state = useReadContracts({
    allowFailure: false,
    contracts: [
      { ...base, functionName: 'FAUCET_AMOUNT' },
      { ...base, functionName: 'FAUCET_COOLDOWN' },
      { ...base, functionName: 'lastClaimedAt', args: [address] },
    ],
    query: { enabled: open && Boolean(contractAddress), retry: false },
  })
  const [amount, cooldown, lastClaim] = state.data ?? []
  const recordedUntil = lastClaim && cooldown ? lastClaim + cooldown : 0n
  const availableAt = recordedUntil > rejectedUntil ? recordedUntil : rejectedUntil
  const blockTime = lastClaim !== undefined && clock !== undefined && lastClaim > clock ? lastClaim : clock
  const remaining = blockTime !== undefined && availableAt > blockTime ? availableAt - blockTime : 0n

  async function onClaim() {
    try {
      await claim(token, state.refetch)
      setRejectedUntil(0n)
    } catch (error) {
      const revert = getContractRevertData(error)
      const available = revert?.errorName === 'FaucetCooldown' ? revert.args?.[0] : undefined
      if (typeof available === 'bigint') setRejectedUntil(available)
    }
  }

  const canClaim = Boolean(contractAddress && state.data && !state.isError && blockTime !== undefined && remaining === 0n && !claiming)
  return (
    <li className="faucet-option">
      <div>
        <strong>{token.symbol}</strong>
        <div className="faucet-status" role="status" aria-live="off">
          {!contractAddress ? 'Token unavailable on this network.'
            : state.isError ? 'Could not read claim status.'
              : remaining > 0n ? <span lang="vi">Thử lại sau {formatWait(remaining)}</span>
                : amount !== undefined ? `${formatTokenAmount(amount)} ${token.symbol} per claim`
                  : 'Reading claim status…'}
        </div>
      </div>
      {state.isError ? (
        <button type="button" disabled={Boolean(claiming)} onClick={() => { void state.refetch() }}>Retry {token.symbol}</button>
      ) : (
        <button type="button" disabled={!canClaim} onClick={() => { void onClaim() }}>
          {claiming === token.name ? `Claiming ${token.symbol}…` : `Claim ${token.symbol}`}
        </button>
      )}
    </li>
  )
}
