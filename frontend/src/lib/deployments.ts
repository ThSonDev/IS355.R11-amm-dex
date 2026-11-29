import { isAddress } from 'viem'
import type { Abi, Address } from 'viem'
import { anvil, sepolia } from 'wagmi/chains'

export type DeployedContract = { address: Address; abi: Abi }
export type Deployment = {
  chainId: number
  deployBlock: number
  contracts: Readonly<Record<string, DeployedContract>>
}

type DeploymentResult =
  | { status: 'ready'; deployment: Deployment }
  | { status: 'unsupported' | 'missing' | 'invalid'; message: string }

const files = import.meta.glob<unknown>(
  ['../../../deployments/anvil.json', '../../../deployments/sepolia.json'],
  { eager: true, import: 'default' },
)

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isContract(value: unknown): value is DeployedContract {
  return isObject(value)
    && typeof value.address === 'string'
    && isAddress(value.address)
    && Array.isArray(value.abi)
    && value.abi.length > 0
    && value.abi.every((entry: unknown) => isObject(entry) && typeof entry.type === 'string')
}

function isDeployment(value: unknown, chainId: number): value is Deployment {
  return isObject(value)
    && value.chainId === chainId
    && typeof value.deployBlock === 'number'
    && Number.isSafeInteger(value.deployBlock)
    && value.deployBlock >= 0
    && isObject(value.contracts)
    && Object.keys(value.contracts).length > 0
    && Object.values(value.contracts).every(isContract)
}

const deployments = new Map<number, DeploymentResult>()

for (const { id, name, file } of [
  { id: anvil.id, name: anvil.name, file: 'anvil.json' },
  { id: sepolia.id, name: sepolia.name, file: 'sepolia.json' },
]) {
  const manifest = files[`../../../deployments/${file}`]
  deployments.set(id, manifest === undefined
    ? { status: 'missing', message: `Chưa có dữ liệu triển khai cho ${name} (${file}).` }
    : isDeployment(manifest, id)
      ? { status: 'ready', deployment: manifest }
      : { status: 'invalid', message: `Dữ liệu triển khai ${file} không hợp lệ.` })
}

export function getDeployment(chainId: number | undefined): DeploymentResult {
  return (chainId === undefined ? undefined : deployments.get(chainId))
    ?? { status: 'unsupported', message: 'Mạng này chưa được hỗ trợ. Hãy chọn Anvil hoặc Sepolia.' }
}

export function getContract(deployment: Deployment, name: string): DeployedContract | undefined {
  return Object.hasOwn(deployment.contracts, name) ? deployment.contracts[name] : undefined
}
