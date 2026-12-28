import { build } from 'vite'
import vue from '@vitejs/plugin-vue'

const built = await build({
  configFile: false, envFile: false, logLevel: 'silent',
  // Library mode leaves the Vue build-time flag for the consumer by default.
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  plugins: [vue()],
  build: { write: false, lib: { entry: process.argv.includes('--dispatch') ? 'dispatch.ts' : 'browser.ts', formats: ['es'] },
           rollupOptions: { output: { inlineDynamicImports: true } } }
})
const chunk = built[0].output.find(item => item.isEntry)
if (!chunk || chunk.imports.length) throw Error('expected single browser module')
process.stdout.write(chunk.code)
