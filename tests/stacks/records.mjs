import { Readable } from 'node:stream'
import assert from 'node:assert/strict'

async function* records(source) {
  const decoder = new TextDecoder('utf-8', { fatal: true })
  let buffer = ''
  for await (const chunk of source) {
    buffer += decoder.decode(chunk, { stream: true })
    let end
    while ((end = buffer.indexOf('\n')) !== -1) {
      yield buffer.slice(0, end).replace(/\r$/, '')
      buffer = buffer.slice(end + 1)
    }
  }
  buffer += decoder.decode()
  if (buffer) yield buffer
}

async function collect(chunks) {
  const rows = []
  for await (const row of records(Readable.from(chunks))) rows.push(row)
  return rows
}

function verify(ok, id) {
  assert.ok(ok, 'violation/' + id)
  console.log('ok/' + id)
}

const sample = Buffer.from('A\r\nB')
verify((await collect([sample])).join('/') === 'A/B', 'single')
const data = Buffer.from('车\r\n🌱\n末')
const rows = await collect(Array.from(data, byte => Buffer.of(byte)))
verify(JSON.stringify(rows) === '["车","🌱","末"]', 'split')
const rejected = await collect([Buffer.of(0xe8, 0xbd)]).then(() => false, e => e instanceof TypeError)
verify(rejected, 'truncated')
