import { useEffect, useRef, useState } from 'react'
import type { Address, Hash } from 'viem'
import { useConfig } from 'wagmi'
import { getAccount, signMessage } from 'wagmi/actions'
import { buildMemoMessage, postReceiptMemo } from './receiptMemo.ts'

type MemoStatus = { phase: 'signing' | 'sending' | 'sent' | 'failed'; message: string }

export function useReceiptMemo() {
  const config = useConfig()
  const [status, setStatus] = useState<MemoStatus>()
  const active = useRef<{ hash: Hash; controller: AbortController; done: Promise<void> } | undefined>(undefined)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      active.current?.controller.abort()
    }
  }, [])

  function begin(hash: Hash, memo: string, sender: Address, chainId: number) {
    if (!mounted.current || active.current?.hash === hash) return
    const previous = active.current
    previous?.controller.abort()
    const controller = new AbortController()
    const { signal } = controller
    const publish = (next: MemoStatus) => {
      if (!signal.aborted && mounted.current) setStatus(next)
    }
    publish({ phase: 'signing', message: 'Sign the receipt memo in your wallet.' })

    const done = Promise.resolve(previous?.done).then(async () => {
      if (signal.aborted) return
      const current = getAccount(config)
      if (current.address !== sender || current.chainId !== chainId || !current.connector) {
        publish({ phase: 'failed', message: 'Memo unsent because the sending wallet or network changed.' })
        return
      }
      let signature
      try {
        signature = await signMessage(config, {
          account: sender, connector: current.connector, message: buildMemoMessage(hash, memo),
        })
      } catch {
        publish({ phase: 'failed', message: 'Memo unsent. The wallet did not complete the signature.' })
        return
      }
      if (signal.aborted) return
      publish({ phase: 'sending', message: 'Sending memo to the receipt service…' })
      try {
        await postReceiptMemo(hash, memo, signature, signal)
        publish({ phase: 'sent', message: 'Memo sent to the receipt service.' })
      } catch {
        publish({ phase: 'failed', message: 'Memo unsent. Check the receipt service connection.' })
      }
    }).catch(() => {
      publish({ phase: 'failed', message: 'Memo unsent. Could not start the wallet signature.' })
    })
    active.current = { hash, controller, done }
  }

  return { status, begin, clearStatus: () => setStatus(undefined) }
}
