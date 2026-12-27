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
  const { app, nextTick } = await mount()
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
  app.unmount()
  console.log('PASS route, Pinia, submit, error, recovery')
} catch (e) {
  console.error(e.message.slice(0, 250))
  process.exitCode = 1
} finally {
  dom.window.close()
}
