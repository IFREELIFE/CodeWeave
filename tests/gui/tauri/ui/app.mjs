import { createApp, ref, h, nextTick } from './vue.mjs'

const invoke = window.__TAURI__.core.invoke
const sample = '18 24 6 12 0 31 5'
const input = ref(sample)
const result = ref('Ready to calculate')
const busy = ref(false)
const failed = ref(false)
let pending
async function calculate() {
  busy.value = true
  failed.value = false
  result.value = 'Calculating…'
  try {
    result.value = await invoke('inspect', { input: input.value })
  } catch (err) {
    failed.value = true
    result.value = typeof err === 'string' ? err : 'Calculation failed'
  } finally {
    busy.value = false
  }
}
createApp({
  render: () => [
    h('small', 'LOCAL / INVENTORY'),
    h('h1', 'Batch inspector'),
    h('form', { onSubmit(event) {
      event.preventDefault()
      if (!busy.value) pending = calculate()
    } }, [
      h('label', { for: 'numbers' }, 'Enter whole quantities separated by spaces.'),
      h('input', { id: 'numbers', value: input.value, readonly: busy.value, onInput(e) {
        if (busy.value) return
        input.value = e.target.value
        failed.value = false
        result.value = 'Ready to calculate'
      } }),
      h('button', { disabled: busy.value, type: 'submit' }, 'Calculate'),
      h('output', { 'aria-live': 'polite', class: { error: failed.value } }, result.value)
    ])
  ]
}).mount('#app')

if (await invoke('smoke_mode')) {
  let passed = true
  for (const [value, expected] of [['-1', 'Use nonnegative quantities'], [sample, '96 units / 7 entries / Peak 31']]) {
    const field = document.querySelector('input')
    field.value = value
    field.dispatchEvent(new Event('input', { bubbles: true }))
    document.querySelector('button').click()
    await pending
    await nextTick()
    passed &&= document.querySelector('output').textContent === expected
  }
  await invoke('finished', { passed })
}
