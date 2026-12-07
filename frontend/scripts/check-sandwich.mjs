// Self-check: node scripts/check-sandwich.mjs (Node >= 24 strips the types)
import assert from 'node:assert/strict'
import { bpsToPercent, sandwichVerdict } from '../src/swap/sandwich.ts'

const row = (cost, attackProfitable, safeToleranceBps) => ({ cost, attackProfitable, safeToleranceBps })
const attack = { grossProfit: '1', victimLoss: '2' }

assert.deepEqual(sandwichVerdict({ attack, costs: [row('0.05', false, 900), row('0.5', false, 2000)] }), { risky: false })
// profitable at the cheap cost only: still risky, tolerance from the 0.05 row, floored
assert.deepEqual(sandwichVerdict({ attack, costs: [row('0.05', true, 37.9), row('0.5', false, 120)] }), { risky: true, safeBps: 37 })
// never below 1 bp, even when the API says 0.4
assert.deepEqual(sandwichVerdict({ attack, costs: [row('0.5', true, 5), row('0.05', true, 0.4)] }), { risky: true, safeBps: 1 })
assert.equal(bpsToPercent(37), '0.37')
assert.equal(bpsToPercent(50), '0.5')
assert.equal(bpsToPercent(1), '0.01')
console.log('[PASS] sandwich helpers')
