import { build } from 'vite'
import vue from '@vitejs/plugin-vue'
import assert from 'node:assert/strict'
import { JSDOM } from 'jsdom'

const bundle = await build({
  configFile: false,
  plugins: [vue()],
  build: {
    write: false, lib: { entry: 'page.ts', formats: ['es'] },
    rollupOptions: { output: { inlineDynamicImports: true } },
  },
})
const chunk = bundle[0].output.find(item => item.isEntry)
const dom = new JSDOM('<main id="app"></main>', { url: 'http://localhost/' })
for (const key of ['window', 'document', 'history', 'location', 'SVGElement', 'Element']) {
  globalThis[key] = dom.window[key]
}
try {
  const { mount } = await import('data:text/javascript;base64,' + Buffer.from(chunk.code).toString('base64'))
  const { app, nextTick, router } = await mount()
  const get = key => document.querySelector(key)
  assert.equal(get('h1').textContent, 'A')
  const submit = async () => {
    get('button').click()
    await nextTick()
  }
  await submit()
  assert.equal(get('output').textContent, '1')
  await submit()
  assert.equal(get('[role=alert]').textContent, 'invalid')
  assert.equal(get('output').textContent, '1')
  get('input').value = '1'
  get('input').dispatchEvent(new window.Event('input'))
  await submit()
  assert.equal(get('output').textContent, '0')
  assert.equal(get('[role=alert]').textContent, '')
  await router.push('/stock/B')
  await nextTick()
  assert.equal(get('h1').textContent, 'B')
  assert.equal(get('output').textContent, '5')
  await submit()
  assert.equal(get('output').textContent, '1')
  await router.push('/stock/A')
  await nextTick()
  assert.equal(get('output').textContent, '0')
  app.unmount()
  assert.equal(get('form'), null)
  console.log('PASS route A-B-A, Pinia, submit, error, recovery, unmount')
} catch (e) {
  console.error(e.message.slice(0, 250))
  process.exitCode = 1
} finally {
  dom.window.close()
}
