import { useQuery } from '@tanstack/react-query'
import { useCallback, useEffect, useState } from 'react'
import type { Address } from 'viem'
import { useConfig, useWatchBlockNumber } from 'wagmi'
import { formatTokenAmount, parseTokenAmount } from '../lib/tokenAmounts.ts'
import { useContractTransaction } from '../lib/useContractTransaction.ts'
import type { ContractTransaction } from '../lib/contractTransaction.ts'
import { useTokenAllowance, useTokenBalance } from '../lib/useToken.ts'
import { displayLiquidityAmount } from './liquidity.ts'
import { farmProjection, formatFarmTime, readFarm } from './farmRewards.ts'
import type { FarmSnapshot } from './farmRewards.ts'
import './PoolFarm.css'

function useFarmElapsed(snapshot: FarmSnapshot | undefined) {
  const [clock, setClock] = useState<{ sampledAt: number; seconds: bigint }>()
  useEffect(() => {
    if (!snapshot || snapshot.finish <= snapshot.timestamp) return
    const duration = snapshot.finish - snapshot.timestamp
    const timer = window.setInterval(() => {
      const milliseconds = Math.max(0, performance.now() - snapshot.sampledAt)
      const seconds = BigInt(Math.floor(milliseconds / 1000))
      setClock({ sampledAt: snapshot.sampledAt, seconds })
      if (seconds >= duration) window.clearInterval(timer)
    }, 1000)
    return () => window.clearInterval(timer)
  }, [snapshot])
  return clock && clock.sampledAt === snapshot?.sampledAt ? clock.seconds : 0n
}

function Amount({ value, unit }: { value?: bigint; unit: string }) {
  return value === undefined ? '—' : (
    <span title={formatTokenAmount(value)}>{displayLiquidityAmount(value)} {unit}</span>
  )
}

function amountFromInput(input: string) {
  try {
    return parseTokenAmount(input)
  } catch {
    return undefined
  }
}

type FarmAction = ContractTransaction & { label: string }

export function PoolFarm({ chainId, wallet, staking }: { chainId: number; wallet: Address; staking: Address }) {
  const config = useConfig()
  const transaction = useContractTransaction()
  const [mode, setMode] = useState<'stake' | 'withdraw'>('stake')
  const [input, setInput] = useState('')
  const [working, setWorking] = useState(false)
  const { balance: walletLp } = useTokenBalance('AMMPair')
  const { balance: walletDex } = useTokenBalance('DEXToken')
  const { allowance } = useTokenAllowance('AMMPair', mode === 'stake' ? staking : undefined)
  const farmQuery = useQuery({
    queryKey: ['pool-farm', chainId, staking, wallet],
    queryFn: () => readFarm(config, chainId, staking, wallet),
    retry: false,
  })
  const { refetch: refreshFarm } = farmQuery
  const refreshOnBlock = useCallback(() => { void refreshFarm({ cancelRefetch: false }) }, [refreshFarm])
  useWatchBlockNumber({ chainId, onBlockNumber: refreshOnBlock })
  const farm = farmQuery.isError ? undefined : farmQuery.data
  const elapsed = useFarmElapsed(farm)
  const projected = farm ? farmProjection(farm, elapsed) : undefined
  const stakingMode = mode === 'stake'
  const available = stakingMode ? walletLp.data : farm?.staked
  const amount = amountFromInput(input)
  const invalid = input.trim() !== '' && amount === undefined
  const readsFailed = farmQuery.isError || (stakingMode && (allowance.isError || walletLp.isError))

  async function run(action: FarmAction, clearInput = false) {
    if (working) return
    setWorking(true)
    try {
      await transaction.mutateAsync({ ...action, chainId, account: wallet })
      if (clearInput) setInput('')
    } catch {
      // The shared transaction hook displays the error and any submitted hash.
    } finally {
      try {
        await refreshFarm()
      } finally {
        setWorking(false)
      }
    }
  }

  let label: string
  let action: FarmAction | undefined
  if (working) label = 'Processing…'
  else if (readsFailed) label = 'Retry farm reads'
  else if (!farm || available === undefined || (stakingMode && allowance.data === undefined)) label = 'Reading farm…'
  else if (invalid) label = 'Enter a valid LP amount'
  else if (available === 0n) label = stakingMode ? 'No LP to stake' : 'No LP to unstake'
  else if (!amount) label = 'Enter an LP amount'
  else if (amount > available) label = stakingMode ? 'Insufficient wallet LP' : 'Insufficient staked LP'
  else if (stakingMode && allowance.data !== undefined && allowance.data < amount) {
    label = 'Approve LP'
    action = { label, contract: 'AMMPair', functionName: 'approve', args: [staking, amount] }
  } else {
    label = stakingMode ? 'Stake LP' : 'Unstake LP'
    action = { label, contract: 'StakingRewards', functionName: mode, args: [amount] }
  }

  return (
    <section className="pool-card pool-farm" aria-labelledby="pool-farm-heading">
      <h2 id="pool-farm-heading">Farm</h2>
      <div className="farm-layout">
        <div>
          <dl className="pool-values farm-metrics">
            <div><dt>Your staked LP</dt><dd><Amount value={farm?.staked} unit="LP" /></dd></div>
            <div><dt>Total staked LP</dt><dd><Amount value={farm?.total} unit="LP" /></dd></div>
            <div><dt>Earned DEX (estimated)</dt><dd><Amount value={projected?.earned} unit="DEX" /></dd></div>
            <div><dt>Claimable at last block</dt><dd><Amount value={farm?.earned} unit="DEX" /></dd></div>
            <div><dt>Estimated DEX per day</dt><dd><Amount value={projected?.daily} unit="DEX" /></dd></div>
            <div><dt>Reward period</dt><dd>{!farm || !projected ? '—' : farm.finish === 0n ? 'Not started'
              : projected.remaining === 0n ? 'Ended' : `${formatFarmTime(projected.remaining)} left`}</dd></div>
            <div><dt>DEX wallet balance</dt><dd><Amount value={walletDex.data} unit="DEX" /></dd></div>
          </dl>
        </div>
        <div>
          <div className="pool-options" role="group" aria-label="Farm action">
            <button type="button" aria-pressed={stakingMode} disabled={working}
              onClick={() => { setMode('stake'); setInput('') }}>Stake</button>
            <button type="button" aria-pressed={!stakingMode} disabled={working}
              onClick={() => { setMode('withdraw'); setInput('') }}>Unstake</button>
          </div>
          <div className="farm-amount">
            <label className="pool-field">
              <span>LP amount</span>
              <input inputMode="decimal" placeholder="0.0" autoComplete="off" value={input}
                disabled={working} aria-invalid={invalid} onChange={(event) => setInput(event.currentTarget.value)}
              />
              <small>{stakingMode ? 'Wallet LP' : 'Staked LP'}: <Amount value={available} unit="LP" /></small>
            </label>
            <div className="pool-options">
              <button type="button" disabled={working || !available}
                onClick={() => { if (available) setInput(formatTokenAmount(available)) }}>MAX</button>
            </div>
          </div>
          <button type="button" className="pool-primary" disabled={working || (!action && !readsFailed)}
            onClick={() => {
              if (action) void run(action, action.functionName !== 'approve')
              else if (readsFailed) {
                void refreshFarm()
                if (stakingMode) void Promise.all([walletLp.refetch(), allowance.refetch()])
              }
            }}>{label}</button>
          <div className="pool-options farm-payouts" role="group" aria-label="Farm rewards">
            <button type="button" disabled={working || !farm?.earned}
              onClick={() => { void run({ label: 'Claim DEX', contract: 'StakingRewards', functionName: 'getReward' }) }}>Claim DEX</button>
            <button type="button" disabled={working || !farm?.staked}
              onClick={() => { void run({ label: 'Exit farm', contract: 'StakingRewards', functionName: 'exit' }, true) }}>Exit farm</button>
          </div>
          <p className="farm-note">Claim keeps LP staked. Exit returns all staked LP and claims any earned DEX.</p>
        </div>
      </div>
    </section>
  )
}
