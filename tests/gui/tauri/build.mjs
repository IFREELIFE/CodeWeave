import { copyFileSync, mkdirSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { deflateSync } from 'node:zlib'

process.chdir(fileURLToPath(new URL('.', import.meta.url)))
mkdirSync('dist', { recursive: true })
for (const file of ['index.html', 'style.css', 'app.mjs']) {
  copyFileSync('ui/' + file, 'dist/' + file)
}
copyFileSync('node_modules/vue/dist/vue.runtime.esm-browser.prod.js', 'dist/vue.mjs')

// Draw a small, original two-bar inventory glyph. Both PNG and ICO are local build outputs.
const word = n => {
  const data = Buffer.alloc(4)
  data.writeUInt32BE(n >>> 0)
  return data
}
function chunk(name, data) {
  const bytes = Buffer.concat([Buffer.from(name), data])
  let crc = 0xffffffff
  for (const b of bytes) {
    crc ^= b
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0)
  }
  return Buffer.concat([word(data.length), bytes, word(~crc)])
}
const pixels = []
for (let y = 0; y < 32; y++) {
  pixels.push(0)
  for (let x = 0; x < 32; x++) {
    const bar = y < 25 && ((x >= 7 && x < 14 && y >= 13) || (x >= 18 && x < 25 && y >= 7))
    pixels.push(...(bar ? [93, 230, 213, 255] : [19, 40, 53, 255]))
  }
}
const png = Buffer.concat([
  Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
  chunk('IHDR', Buffer.concat([word(32), word(32), Buffer.from([8, 6, 0, 0, 0])])),
  chunk('IDAT', deflateSync(Buffer.from(pixels))),
  chunk('IEND', Buffer.alloc(0))
])
const dir = Buffer.from([0, 0, 1, 0, 1, 0, 32, 32, 0, 0, 1, 0, 32, 0, 0, 0, 0, 0, 22, 0, 0, 0])
dir.writeUInt32LE(png.length, 14)
mkdirSync('icons', { recursive: true })
writeFileSync('icons/icon.png', png)
writeFileSync('icons/icon.ico', Buffer.concat([dir, png]))
