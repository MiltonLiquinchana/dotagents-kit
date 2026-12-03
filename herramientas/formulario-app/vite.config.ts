import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, lstatSync, writeFileSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const app = dirname(fileURLToPath(import.meta.url));
function huella(): string {
  const archivos = new Set(['package.json', 'package-lock.json', 'index.html', 'vite.config.ts']);
  for (const n of readdirSync(app)) if (/^tsconfig.*\.json$/.test(n)) archivos.add(n);
  function recorrer(dir: string) {
    for (const n of readdirSync(join(app, dir))) {
      const ruta = join(dir, n), stat = lstatSync(join(app, ruta));
      if (stat.isSymbolicLink()) throw new Error('Enlaces en fuentes no admitidos');
      if (stat.isDirectory()) recorrer(ruta);
      else archivos.add(relative(app, join(app, ruta)).split('\\').join('/'));
    }
  }
  recorrer('src');
  const hash = createHash('sha256');
  for (const ruta of [...archivos].sort((a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b)))) {
    const bytes = readFileSync(join(app, ruta));
    hash.update(Buffer.from(ruta + '\0' + bytes.length + '\0'));
    hash.update(bytes);
  }
  return 'sha256:' + hash.digest('hex');
}

export default defineConfig({
  root: app,
  plugins: [react(), viteSingleFile(), {
    name: 'huella-y-salida-formulario', enforce: 'post',
    transformIndexHtml: { order: 'post', handler(html) {
      return html.replace('name="formulario-fuente" content="pendiente"', `name="formulario-fuente" content="${huella()}"`);
    } },
    writeBundle: { order: 'post', handler() {
      const html = readFileSync(join(app, '../.formulario-build/index.html'), 'utf8');
      if (/(?:src|href)\s*=\s*["']?(?:https?:|\/\/)|url\(\s*["']?(?:https?:|\/\/)|@import/i.test(html)
        || /<script\b[^>]*\bsrc\s*=/i.test(html) || /<link\b[^>]*rel=["']stylesheet/i.test(html)) {
        throw new Error('La compilación dejó recursos fuera del HTML');
      }
      writeFileSync(join(app, '../formulario.html'), html);
    } }
  }],
  build: { outDir: '../.formulario-build', emptyOutDir: true, assetsInlineLimit: Infinity,
    cssCodeSplit: false, sourcemap: false, rollupOptions: { output: { inlineDynamicImports: true } } }
});
