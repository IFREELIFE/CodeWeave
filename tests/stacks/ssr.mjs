import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { createPinia, defineStore } from 'pinia'
import assert from 'node:assert/strict'

const useCart = defineStore('cart', { state: () => ({ label: '', count: 0 }) })

async function render(label, count, pause) {
  const pinia = createPinia()
  const cart = useCart(pinia)
  cart.$patch({ label, count })
  const app = createSSRApp({
    setup() {
      const model = useCart(pinia)
      return () => h('output', model.label + ':' + model.count)
    },
  })
  app.use(pinia)
  await pause
  const html = await renderToString(app)
  // Embed serialized state in a non-executable JSON script element.
  const state = JSON.stringify(pinia.state.value).replaceAll('<', '\\u003c')
  return { html, state }
}

function verify(condition, id) {
  assert.ok(condition, 'violation/' + id)
  console.log('ok/' + id)
}

const firstGate = Promise.withResolvers()
const first = render('first', 0, firstGate.promise)
const second = await render('second', 1)
verify(second.html === '<output>second:1</output>', 'render')
firstGate.resolve()
const before = await first
verify(before.html === '<output>first:0</output>' && JSON.parse(before.state).cart.label === 'first', 'isolation')
const edge = await render('</script>', 2)
verify(!edge.state.includes('<') && JSON.parse(edge.state).cart.label === '</script>', 'serialize')
