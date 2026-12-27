<script setup lang="ts">
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { parse } from './stock'

const route = useRoute()
const stock = defineStore('stock', { state: () => parse({ left: 5 }) })()
const qty = ref(4)
const error = ref('')
function take() {
  if (!Number.isSafeInteger(qty.value) || qty.value < 1 || qty.value > stock.left) {
    error.value = 'invalid'
    return
  }
  stock.$patch({ left: stock.left - qty.value })
  error.value = ''
}
</script>

<template>
  <form @submit.prevent="take">
    <h1>{{ route.params.sku }}</h1>
    <label>Quantity<input type="number" v-model.number="qty"></label>
    <button>Take</button>
    <output>{{ stock.left }}</output>
    <span role="alert">{{ error }}</span>
  </form>
</template>
