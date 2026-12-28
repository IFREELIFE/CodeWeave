<script setup lang="ts">
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { parse } from './stock'

const route = useRoute()
const stock = defineStore('stock', { state: () => ({ balances: {} as Record<string, number> }) })()
const key = computed(() => 'sku:' + String(route.params.sku))
const left = computed(() => stock.balances[key.value] ?? parse({ left: 5 }).left)
const qty = ref(4)
const error = ref('')
watch(key, () => { error.value = ''; qty.value = 4 })
function take() {
  if (!Number.isSafeInteger(qty.value) || qty.value < 1 || qty.value > left.value) {
    error.value = 'invalid'
    return
  }
  stock.balances[key.value] = left.value - qty.value
  error.value = ''
}
</script>

<template>
  <form @submit.prevent="take">
    <h1>{{ route.params.sku }}</h1>
    <label>Quantity<input type="number" v-model.number="qty"></label>
    <button>Take</button>
    <output>{{ left }}</output>
    <span role="alert">{{ error }}</span>
  </form>
</template>
