import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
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
let rejectOld
const staleError = load(new Promise((_, reject) => { rejectOld = reject }))
await load(Promise.resolve({ left: 0 }))
rejectOld(new Error("old failure"))
await staleError
assert.deepEqual(calls, [{ left: 1 }, { left: 0 }])
await assert.rejects(load(Promise.reject(new Error("offline"))), /offline/)
assert.deepEqual(calls, [{ left: 1 }, { left: 0 }])
if (process.argv[2] === "--consume") {
  const batch = JSON.parse(readFileSync(0, "utf8"))
  assert.equal(batch.length, 5)
  for (const row of batch) assert.deepEqual(parse(row), { left: 1 })
}
console.log(JSON.stringify(calls[0]))
