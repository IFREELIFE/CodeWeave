<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { parse } from './stock'

const qty = ref(4)
const left = ref<number>()
const busy = ref(false)
const error = ref('')
let pending: { key: string, qty: number } | undefined

async function refresh() {
  const response = await fetch('/stock')
  if (!response.ok) throw Error()
  left.value = parse(await response.json()).left
}
onMounted(() => refresh().catch(() => { error.value = '读取失败' }))

async function submit() {
  if (busy.value || left.value === undefined) return
  busy.value = true
  error.value = ''
  pending ??= { key: crypto.randomUUID(), qty: qty.value }
  try {
    const response = await fetch('/take', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(pending)
    })
    if (response.status === 409) {
      error.value = (await response.json()).detail === 'insufficient' ? '库存不足' : '请求冲突'
    } else {
      if (!response.ok) throw Error()
      parse(await response.json())
    }
    await refresh()
    pending = undefined
  } catch {
    error.value = '结果未确认，请重试原请求'
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <form @submit.prevent="submit">
    <label for="qty">出库数量</label>
    <input id="qty" name="qty" v-model.number="qty" type="number" min="1" max="2147483647"
           step="1" required :readonly="busy || !!pending" />
    <button type="submit" :disabled="busy || left === undefined">确认出库</button>
    <p>库存 <output>{{ left }}</output></p>
    <p role="alert">{{ error }}</p>
  </form>
</template>
