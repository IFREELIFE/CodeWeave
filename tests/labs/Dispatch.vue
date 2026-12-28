<script setup lang="ts">
import {ref} from 'vue'
const qty = ref(4)
const result = ref('Ready')
const busy = ref(false)
type Command = {key: string, qty: string}
const pending = ref<Command>()
const slot = 'dispatch.pending.v1'
const blocked = ref(false)

// This demo has one operator per browser tab. Never replay automatically.
try {
  const raw = sessionStorage.getItem(slot)
  if (raw !== null) {
    const record = JSON.parse(raw)
    if (typeof record?.key !== 'string' || !/^[\da-f-]{36}$/.test(record.key) ||
        typeof record.qty !== 'string' || !/^[1-9]\d{0,9}$/.test(record.qty) ||
        Number(record.qty) > 2147483647) throw Error()
    qty.value = Number(record.qty)
    pending.value = {key: record.key, qty: record.qty}
    result.value = 'Unconfirmed'
  }
} catch {
  blocked.value = true
  result.value = 'Check pending receipt'
}

async function send() {
  if (busy.value || blocked.value) return
  busy.value = true
  try {
    if (!pending.value) {
      const command = {key: crypto.randomUUID(), qty: String(qty.value)}
      sessionStorage.setItem(slot, JSON.stringify(command))
      pending.value = command
    }
    const r = await fetch('/order', {method: 'POST', body: new URLSearchParams(pending.value)})
    const text = await r.text()
    if (r.status === 409) result.value = 'Conflict'
    else if (r.ok && /^\d+$/.test(text)) result.value = 'Receipt balance ' + text
    else throw Error()
    sessionStorage.removeItem(slot)
    pending.value = undefined
  } catch {
    result.value = pending.value ? 'Unconfirmed' : 'Storage unavailable'
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <form @submit.prevent="send">
    <label>Quantity <input type="number" min="1" max="2147483647" required v-model.number="qty"
                            :readonly="!!pending" /></label>
    <button :disabled="busy || blocked">{{ pending ? 'Retry' : 'Dispatch' }}</button>
    <output>{{ result }}</output>
  </form>
</template>
