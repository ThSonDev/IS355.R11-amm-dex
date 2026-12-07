// Web Crypto decryption of a receipt envelope (backend/tests/interop is the reference). No imports so Node can run it too.
export type Envelope = { v: number; alg: string; iv: string; ciphertext: string }

const fromBase64 = (value: string) => Uint8Array.from(atob(value), (char) => char.charCodeAt(0))
const fromHex = (value: string) => Uint8Array.from(value.replace(/^0x/, '').match(/../g) ?? [], (byte) => parseInt(byte, 16))

/** Decrypt with the AES-256 key (0x-hex) issued by POST /receipts/key; the 16-byte GCM tag is the tail of `ciphertext`. */
export async function decryptReceipt(envelope: Envelope, keyHex: string): Promise<Record<string, unknown>> {
  if (envelope.v !== 1 || envelope.alg !== 'AES-256-GCM') {
    throw new Error('Unsupported receipt format')
  }
  const key = await crypto.subtle.importKey('raw', fromHex(keyHex), { name: 'AES-GCM' }, false, ['decrypt'])
  const plain = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: fromBase64(envelope.iv), tagLength: 128 }, key, fromBase64(envelope.ciphertext),
  )
  return JSON.parse(new TextDecoder().decode(plain)) as Record<string, unknown>
}
