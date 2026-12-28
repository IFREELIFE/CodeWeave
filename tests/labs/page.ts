import { createApp, h, nextTick } from 'vue'
import { createPinia } from 'pinia'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'
import Balance from './Balance.vue'

export async function mount() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/stock/:sku', component: Balance }],
  })
  await router.push('/stock/A')
  const app = createApp({ render: () => h(RouterView) })
  app.use(createPinia()).use(router).mount('#app')
  return { app, nextTick, router }
}
