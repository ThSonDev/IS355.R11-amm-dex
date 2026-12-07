import type { Hex } from 'viem'

// Wallet-signed authorization for the backend (API contract BE-21, ARCHITECTURE 5.1 "Retrieve").
export type AuthPurpose = 'receipt-key' | 'proposal-upload'

export type AuthFields = {
  domain: string
  purpose: AuthPurpose
  chainId: number
  /** receipt-key: txHash (lowercase). proposal-upload: "sha256:" + hex of the PDF bytes. */
  subject: string
  nonce: string
  expiresAt: string
}

/** The exact 7-line text the backend rebuilds; a golden test pins it on both sides. */
export function buildAuthMessage(f: AuthFields) {
  return [
    'IS355 AMM DEX Authorization',
    `domain: ${f.domain}`,
    `purpose: ${f.purpose}`,
    `chainId: ${f.chainId}`,
    `subject: ${f.subject}`,
    `nonce: ${f.nonce}`,
    `expiresAt: ${f.expiresAt}`,
  ].join('\n')
}

/** status 0 means the backend could not be reached at all. */
export class ApiError extends Error {
  status: number
  constructor(status: number, detail: string) {
    super(detail)
    this.status = status
  }
}

/** fetch + JSON; any non-2xx becomes an ApiError carrying FastAPI's `detail`. */
export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, init)
  } catch {
    throw new ApiError(0, 'backend unreachable')
  }
  const body: unknown = await response.json().catch(() => undefined)
  if (!response.ok) {
    const detail = typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string'
      ? body.detail : response.statusText
    throw new ApiError(response.status, detail)
  }
  return body as T
}

/** Vietnamese text for the failures every backend call can have; `byStatus` adds the endpoint-specific ones. */
export function describeApiError(error: ApiError, byStatus: Record<number, string> = {}) {
  if (byStatus[error.status]) return byStatus[error.status]
  if (error.status === 0) return 'Không kết nối được backend (localhost:8000). Hãy kiểm tra dịch vụ đang chạy.'
  if (error.status === 401) return `Chữ ký không hợp lệ (${error.message}). Hãy thử lại để ký phiên mới.`
  return `Backend trả lỗi ${error.status}: ${error.message}`
}

/** Fetch a one-time nonce, have the wallet sign the message, return the fields both POST endpoints need. */
export async function signAuth(
  sign: (message: string) => Promise<Hex>,
  purpose: AuthPurpose,
  chainId: number,
  subject: string,
) {
  const { nonce, expiresAt } = await apiFetch<{ nonce: string; expiresAt: string }>('/auth/nonce')
  const domain = window.location.host
  const signature = await sign(buildAuthMessage({ domain, purpose, chainId, subject, nonce, expiresAt }))
  return { nonce, expiresAt, domain, signature }
}
