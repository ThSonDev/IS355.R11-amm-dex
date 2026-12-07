// Self-check, no test runner: node --experimental-strip-types is built in on Node >= 24.
// usage: node scripts/check-receipts.mjs <sample_bundle.json>   (python -m backend.tests.interop.generate_sample)
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { buildAuthMessage } from '../src/lib/auth.ts'
import { decryptReceipt } from '../src/history/receiptCrypto.ts'

// Golden vector from the BE-21 API contract (section 1).
assert.equal(
  buildAuthMessage({
    domain: 'localhost:5173', purpose: 'receipt-key', chainId: 31337,
    subject: '0x00000000000000000000000000000000000000000000000000000000000000ab',
    nonce: '0123456789abcdef0123456789abcdef', expiresAt: '2026-12-07T10:05:00Z',
  }),
  'IS355 AMM DEX Authorization\ndomain: localhost:5173\npurpose: receipt-key\nchainId: 31337\nsubject: 0x00000000000000000000000000000000000000000000000000000000000000ab\nnonce: 0123456789abcdef0123456789abcdef\nexpiresAt: 2026-12-07T10:05:00Z',
)

const { envelope, k_base64: k, expected_receipt: expected } = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))
const keyHex = `0x${Buffer.from(k, 'base64').toString('hex')}`
assert.deepEqual(await decryptReceipt(envelope, keyHex), expected)
await assert.rejects(decryptReceipt(envelope, `0x${'00'.repeat(32)}`)) // wrong key must fail, not return junk
console.log('[PASS] auth golden vector + receipt decrypt')
