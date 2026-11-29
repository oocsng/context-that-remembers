import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'

// the lettering code lives in redraw/ and is used from source (it has no third-party imports)
const lt = (name: string) => fileURLToPath(new URL(`../redraw/packages/${name}/src/index.ts`, import.meta.url))

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@lt/core': lt('core'), '@lt/render': lt('render') } },
  server: { proxy: { '/api': 'http://127.0.0.1:8000' }, fs: { allow: ['.', '../redraw/packages'] } },
  build: { outDir: '../src/web/static', emptyOutDir: true },
})
