import test from 'node:test'
import assert from 'node:assert/strict'
import {latest} from './latest.mjs'

function environment() {
  const calls = new Map(), values = []
  const api = latest((k, signal) => {
    const pending = Promise.withResolvers()
    calls.set(k, {...pending, signal})
    return pending.promise
  }, v => values.push(v))
  return {api, calls, values}
}
test('late and zero', async () => {
  const {api, calls, values} = environment()
  const a = api.run(1), b = api.run(2)
  assert.ok(calls.get(1).signal.aborted)
  calls.get(2).resolve(0)
  await b
  calls.get(1).resolve(1)
  assert.equal(await a, undefined)
  assert.deepEqual(values, [0])
})
test('cancel then stale error', async () => {
  const {api, calls, values} = environment()
  const a = api.run(1)
  api.cancel()
  api.cancel()
  assert.ok(calls.get(1).signal.aborted)
  calls.get(1).reject(new Error())
  assert.equal(await a, undefined)
  assert.deepEqual(values, [])
})
test('throw and rejection', async () => {
  const err = new Error()
  for (const load of [()=>{throw err}, ()=>Promise.reject(err)]) {
    await assert.rejects(latest(load, assert.fail).run('a'), e=>e===err)
  }
})
test('synchronous abort reentry', async () => {
  const {api, calls, values} = environment()
  const a = api.run(1)
  let c
  calls.get(1).signal.addEventListener('abort', () => { c = api.run(3) })
  const b = api.run(2)
  assert.equal(calls.size, 3)
  assert.ok(calls.get(2).signal.aborted)
  for (const key of [3,1,2]) calls.get(key).resolve(key)
  await Promise.all([a,b,c])
  assert.deepEqual(values, [3])
})
