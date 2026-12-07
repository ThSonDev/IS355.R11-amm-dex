import { decodeFunctionData, encodeFunctionData, keccak256, parseAbi, toBytes } from 'viem'
import type { Address, Hash, Hex } from 'viem'
import { getLogs } from 'viem/actions'
import type { Config } from 'wagmi'
import { getBlock, readContracts } from 'wagmi/actions'
import { LOG_CHUNK_BLOCKS } from '../lib/logChunk.ts'

// ARCHITECTURE 4.6: the Governor, its Timelock, the DEX token (votes) and AMMPair.setFee.
export const governorAbi = parseAbi([
  'event ProposalCreated(uint256 proposalId, address proposer, address[] targets, uint256[] values, string[] signatures, bytes[] calldatas, uint256 voteStart, uint256 voteEnd, string description)',
  'function state(uint256 proposalId) view returns (uint8)',
  'function proposalVotes(uint256 proposalId) view returns (uint256 againstVotes, uint256 forVotes, uint256 abstainVotes)',
  'function proposalEta(uint256 proposalId) view returns (uint256)',
  'function hasVoted(uint256 proposalId, address account) view returns (bool)',
  'function proposalThreshold() view returns (uint256)',
  'function votingDelay() view returns (uint256)',
  'function votingPeriod() view returns (uint256)',
  'function quorum(uint256 timepoint) view returns (uint256)',
])
const tokenAbi = parseAbi([
  'function balanceOf(address account) view returns (uint256)',
  'function getVotes(address account) view returns (uint256)',
  'function delegates(address account) view returns (address)',
])
const pairAbi = parseAbi([
  'function feeBps() view returns (uint16)',
  'function MAX_FEE_BPS() view returns (uint16)',
  'function setFee(uint16 newFeeBps)',
])
const timelockAbi = parseAbi(['function getMinDelay() view returns (uint256)'])

/** IGovernor.ProposalState, in enum order. */
export const proposalStates = [
  'Pending', 'Active', 'Canceled', 'Defeated', 'Succeeded', 'Queued', 'Expired', 'Executed',
] as const
export type ProposalStateName = (typeof proposalStates)[number]

export type Support = 0 | 1 | 2 // Against, For, Abstain (GovernorCountingSimple)

export type Proposal = {
  id: bigint
  proposer: Address
  targets: readonly Address[]
  values: readonly bigint[]
  calldatas: readonly Hex[]
  voteStart: bigint
  voteEnd: bigint
  /** The exact on-chain description. queue/execute must hash this string, never a rebuilt one. */
  description: string
  descriptionHash: Hash
  title: string
  cid?: string
  /** New fee if the proposal is a single AMMPair.setFee call. */
  newFeeBps?: number
  createdBlock: bigint
  transactionHash: Hash
  state: ProposalStateName
  votes: { against: bigint; for: bigint; abstain: bigint }
  /** Timelock ETA in seconds (0 until queued). */
  eta: bigint
  hasVoted: boolean
}

export type GovernanceContracts = { governor: Address; token: Address; pair: Address; timelock: Address }

// --- description format: "# <title>\n\nipfs://<CID>" (ARCHITECTURE 4.6) ---

export function buildDescription(title: string, cid: string) {
  return `# ${title.trim()}\n\nipfs://${cid.trim()}`
}

export function parseDescription(description: string) {
  const firstLine = description.split('\n', 1)[0] ?? ''
  const title = firstLine.replace(/^#\s*/, '').trim() || 'Untitled proposal'
  const cid = /ipfs:\/\/([A-Za-z0-9]+)/.exec(description)?.[1]
  return { title, cid }
}

export function descriptionHash(description: string): Hash {
  return keccak256(toBytes(description))
}

/** Loose CID check (CIDv0 "Qm…" or CIDv1 base32 "b…"); the gateway link lets the user verify the file. */
export function looksLikeCid(value: string) {
  return /^(Qm[1-9A-HJ-NP-Za-km-z]{44}|b[a-z2-7]{20,})$/.test(value.trim())
}

export const ipfsGateway = (import.meta.env.VITE_IPFS_GATEWAY ?? 'http://127.0.0.1:8080').replace(/\/+$/, '')
export function gatewayUrl(cid: string) {
  return `${ipfsGateway}/ipfs/${cid}`
}

export function setFeeCalldata(newFeeBps: number) {
  return encodeFunctionData({ abi: pairAbi, functionName: 'setFee', args: [newFeeBps] })
}

function decodeFee(pair: Address, targets: readonly Address[], calldatas: readonly Hex[]) {
  if (targets.length !== 1 || targets[0].toLowerCase() !== pair.toLowerCase()) return undefined
  try {
    const call = decodeFunctionData({ abi: pairAbi, data: calldatas[0] })
    return call.functionName === 'setFee' ? Number(call.args[0]) : undefined
  } catch {
    return undefined
  }
}

/** Fee in basis points shown as a percentage, e.g. 30 -> "0.30%". */
export function formatBps(bps: number | bigint) {
  return `${(Number(bps) / 100).toFixed(2)}%`
}

// --- reads ---

export type GovernanceSnapshot = Awaited<ReturnType<typeof readGovernance>>

/** Governance parameters and the wallet's voting power, read at one block. */
export async function readGovernance(config: Config, chainId: number, c: GovernanceContracts, wallet: Address) {
  const block = await getBlock(config, { chainId, blockTag: 'latest' })
  const gov = { address: c.governor, abi: governorAbi, chainId }
  const token = { address: c.token, abi: tokenAbi, chainId }
  const pair = { address: c.pair, abi: pairAbi, chainId }
  const [threshold, votingDelay, votingPeriod, quorum, balance, votes, delegatee, feeBps, maxFeeBps, minDelay] =
    await readContracts(config, {
      allowFailure: false,
      blockNumber: block.number,
      contracts: [
        { ...gov, functionName: 'proposalThreshold' },
        { ...gov, functionName: 'votingDelay' },
        { ...gov, functionName: 'votingPeriod' },
        // quorum() needs a past block; use the previous one.
        { ...gov, functionName: 'quorum', args: [block.number > 0n ? block.number - 1n : 0n] },
        { ...token, functionName: 'balanceOf', args: [wallet] },
        { ...token, functionName: 'getVotes', args: [wallet] },
        { ...token, functionName: 'delegates', args: [wallet] },
        { ...pair, functionName: 'feeBps' },
        { ...pair, functionName: 'MAX_FEE_BPS' },
        { address: c.timelock, abi: timelockAbi, chainId, functionName: 'getMinDelay' },
      ],
    })
  return {
    blockNumber: block.number,
    timestamp: block.timestamp,
    sampledAt: performance.now(),
    threshold, votingDelay, votingPeriod, quorum, balance, votes, delegatee, feeBps, maxFeeBps, minDelay,
  }
}

const proposalCreated = governorAbi[0]
const LOG_RANGE = LOG_CHUNK_BLOCKS - 1n

/** All proposals since deployment, newest first, with their state and tallies at the latest block. */
export async function readProposals(
  config: Config, chainId: number, c: GovernanceContracts, deployBlock: bigint, wallet: Address,
): Promise<Proposal[]> {
  const client = config.getClient({ chainId })
  const latest = await getBlock(config, { chainId, blockTag: 'latest' })
  const logs = []
  for (let from = deployBlock; from <= latest.number; from += LOG_RANGE + 1n) {
    const to = from + LOG_RANGE < latest.number ? from + LOG_RANGE : latest.number
    logs.push(...await getLogs(client, {
      address: c.governor, event: proposalCreated, fromBlock: from, toBlock: to, strict: true,
    }))
  }
  if (logs.length === 0) return []

  const gov = { address: c.governor, abi: governorAbi, chainId }
  const reads = await readContracts(config, {
    allowFailure: false,
    blockNumber: latest.number,
    contracts: logs.flatMap(({ args }) => [
      { ...gov, functionName: 'state', args: [args.proposalId] },
      { ...gov, functionName: 'proposalVotes', args: [args.proposalId] },
      { ...gov, functionName: 'proposalEta', args: [args.proposalId] },
      { ...gov, functionName: 'hasVoted', args: [args.proposalId, wallet] },
    ] as const),
  })

  return logs.map((log, i) => {
    const { args } = log
    const state = reads[i * 4] as number
    const [against, forVotes, abstain] = reads[i * 4 + 1] as readonly [bigint, bigint, bigint]
    const { title, cid } = parseDescription(args.description)
    return {
      id: args.proposalId,
      proposer: args.proposer,
      targets: args.targets,
      values: args.values,
      calldatas: args.calldatas,
      voteStart: args.voteStart,
      voteEnd: args.voteEnd,
      description: args.description,
      descriptionHash: descriptionHash(args.description),
      title,
      cid,
      newFeeBps: decodeFee(c.pair, args.targets, args.calldatas),
      createdBlock: log.blockNumber,
      transactionHash: log.transactionHash,
      state: proposalStates[state] ?? 'Pending',
      votes: { against, for: forVotes, abstain },
      eta: reads[i * 4 + 2] as bigint,
      hasVoted: reads[i * 4 + 3] as boolean,
    }
  }).reverse()
}

/** Short human text for when voting opens or closes, from block numbers (the Governor clock). */
export function blockTiming(proposal: Pick<Proposal, 'state' | 'voteStart' | 'voteEnd'>, current: bigint) {
  // Voting opens when block > voteStart (snapshot) and closes after voteEnd (deadline).
  if (proposal.state === 'Pending') {
    const blocks = proposal.voteStart + 1n - current
    return `Voting opens in ${blocks > 0n ? blocks : 0n} block${blocks === 1n ? '' : 's'}`
  }
  if (proposal.state === 'Active') {
    const blocks = proposal.voteEnd + 1n - current
    return `Voting closes in ${blocks > 0n ? blocks : 0n} block${blocks === 1n ? '' : 's'}`
  }
  return `Voting blocks ${proposal.voteStart + 1n}–${proposal.voteEnd}`
}
