import assert from "node:assert/strict"
import { parse, latest } from "./stock.js"

for (const left of [false, -1, 1.2, "2", null, 2 ** 53, undefined]) {
  assert.throws(() => parse({ left }), TypeError)
}
assert.deepEqual(parse({ left: 0 }), { left: 0 })
let finish
const stale = new Promise(resolve => { finish = resolve })
const calls = []
const load = latest(x => calls.push(x))
const pending = load(stale)
await load(Promise.resolve({ left: 1 }))
finish({ left: 5 })
await pending
await assert.rejects(load(Promise.reject(new Error("offline"))), /offline/)
assert.deepEqual(calls, [{ left: 1 }])
console.log(JSON.stringify(calls[0]))
