import test from 'node:test'
import assert from 'node:assert/strict'
import { latest, parse, readStock } from './stock.ts'
import { createServer } from 'node:http'
import { once } from 'node:events'

test('real HTTP status and wire values are checked separately', async () => {
  const server = createServer((req, res) => {
    res.writeHead(req.url === '/busy' ? 503 : 200, { 'Content-Type': 'application/json' })
    res.end(JSON.stringify({ left: req.url === '/bad' ? '1' : 1 }))
  })
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  try {
    const get = async path => readStock(await fetch('http://127.0.0.1:' + server.address().port + path,
      { signal: AbortSignal.timeout(4000), redirect: 'error' }))
    assert.deepEqual(await get('/ok'), { left: 1 })
    await assert.rejects(get('/busy'), /HTTP 503/)
    await assert.rejects(get('/bad'), TypeError)
  } finally {
    const closed = once(server, 'close')
    server.close()
    await closed
  }
})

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
