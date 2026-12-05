import { useCallback, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useConfig } from 'wagmi'
import type { TransactionUpdate } from './contractTransaction.ts'
import { TransactionToastContext } from './useContractTransaction.ts'
import type { TransactionToast } from './useContractTransaction.ts'
import './transactionToasts.css'

const titles: Record<TransactionUpdate['phase'], string> = {
  simulating: 'Đang kiểm tra giao dịch',
  signature: 'Chờ ký trong ví',
  pending: 'Đang chờ xác nhận',
  success: 'Giao dịch thành công',
  error: 'Lỗi giao dịch',
}

export function TransactionToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<TransactionToast[]>([])
  const sequence = useRef(0)
  const { chains } = useConfig()
  const nextId = useCallback(() => ++sequence.current, [])
  const publish = useCallback((toast: TransactionToast) => {
    setToasts((current) => current.some(({ id }) => id === toast.id)
      ? current.map((item) => item.id === toast.id ? toast : item)
      : [...current, toast])
  }, [])

  return (
    <TransactionToastContext.Provider value={{ nextId, publish }}>
      {children}
      <div className="transaction-toasts" aria-label="Thông báo giao dịch" lang="vi">
        {toasts.map(({ id, label, update }) => {
          const explorer = 'chainId' in update
            ? chains.find((chain) => chain.id === update.chainId)?.blockExplorers?.default.url
            : undefined
          const hash = 'hash' in update ? update.hash : undefined
          return (
            <div className="transaction-toast" data-phase={update.phase} key={id}>
              <div role={update.phase === 'error' ? 'alert' : 'status'}>
                <strong>{label} · {titles[update.phase]}</strong>
                {update.phase === 'error' && <p>{update.message}</p>}
              </div>
              {hash && (explorer
                ? <a href={`${explorer}/tx/${hash}`} target="_blank" rel="noreferrer">Xem giao dịch</a>
                : <code>{hash}</code>)}
              {(update.phase === 'success' || update.phase === 'error') && (
                <button
                  type="button"
                  aria-label="Đóng thông báo"
                  onClick={() => setToasts((current) => current.filter((toast) => toast.id !== id))}
                >
                  ×
                </button>
              )}
            </div>
          )
        })}
      </div>
    </TransactionToastContext.Provider>
  )
}
