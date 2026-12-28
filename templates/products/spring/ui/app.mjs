import { createApp, ref, h } from './vue.runtime.esm-browser.prod.js'

const balance = ref('…')
const qty = ref('1')
const pending = ref(false)
const message = ref('')
async function request(take) {
  if (pending.value) return
  pending.value = true
  try {
    const response = take
      ? await fetch('/take?qty=' + encodeURIComponent(qty.value), { method: 'POST' })
      : await fetch('/stock', { cache: 'no-store' })
    if (response.ok) {
      balance.value = await response.text()
      message.value = take ? '已出库' : '已更新'
    } else {
      message.value = response.status === 409 ? '库存不足，请刷新余额' : '请求未成功，请检查数量'
    }
  } catch {
    message.value = '网络中断，请先刷新核对库存'
  } finally {
    pending.value = false
  }
}
createApp({ render: () => [
  h('h1', '可用库存 ' + balance.value),
  h('form', { onSubmit(e) { e.preventDefault(); request(true) } }, [
    h('label', { for: 'qty' }, '出库数量'),
    h('input', { id: 'qty', type: 'number', min: 1, step: 1, required: true,
      value: qty.value, onInput: e => { qty.value = e.target.value } }),
    h('button', { disabled: pending.value }, '确认出库'),
    h('button', { type: 'button', disabled: pending.value, onClick: () => request(false) }, '刷新余额')
  ]),
  h('p', { role: 'status' }, message.value)
] }).mount('#app')
request(false)
