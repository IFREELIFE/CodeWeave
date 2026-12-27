import test from 'node:test'
import assert from 'node:assert/strict'
import { latest, parse } from './stock.ts'

test('stock response preserves zero and ignores unknown fields', () => {
  assert.deepEqual(parse({ left: 0, extra: 'v2' }), { left: 0 })
})

test('wire values are not coerced', () => {
  for (const left of ['4', null, 1.2, true, -1, 2 ** 53]) {
    assert.throws(() => parse({ left }), TypeError)
  }
})

test('an old success cannot replace a newer failed request', async () => {
  const history = []
  const load = latest(value => history.push(value))
  let release
  const old = load(new Promise(resolve => { release = resolve }))
  await assert.rejects(load(Promise.reject(new Error('current'))), /current/)
  release({ left: 8 })
  await old
  assert.deepEqual(history, [])
})
