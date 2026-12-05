import { useMutation, useQueryClient } from '@tanstack/react-query'
import { createContext, useContext } from 'react'
import { useConfig } from 'wagmi'
import { executeContractTransaction } from './contractTransaction.ts'
import type { ContractTransaction, SubmittedTransaction, TransactionUpdate } from './contractTransaction.ts'

export type TransactionToast = { id: number; label: string; update: TransactionUpdate }
export const TransactionToastContext = createContext<{
  nextId: () => number
  publish: (toast: TransactionToast) => void
} | undefined>(undefined)

export function useContractTransaction() {
  const config = useConfig()
  const queryClient = useQueryClient()
  const toasts = useContext(TransactionToastContext)
  if (!toasts) throw new Error('TransactionToastProvider is missing.')

  return useMutation({
    retry: false,
    mutationFn: ({ label, onBroadcast, ...transaction }: ContractTransaction & {
      label: string
      onBroadcast?: (submitted: SubmittedTransaction) => void
    }) => {
      const id = toasts.nextId()
      return executeContractTransaction(config, transaction, (update) => {
        toasts.publish({ id, label, update })
      }, onBroadcast)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['readContract'] }),
  })
}
