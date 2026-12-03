// Compila los módulos reales y un adaptador SSR temporal, sin modificar src ni usar red.
import { mkdtempSync, readFileSync, writeFileSync, renameSync, symlinkSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const app = fileURLToPath(new URL('..', import.meta.url));
const temporal = mkdtempSync(join(tmpdir(), 'formulario-modulos-'));
symlinkSync(join(app, 'node_modules'), join(temporal, 'node_modules'), 'dir');
for (const nombre of ['logica.ts', 'presentacion.tsx']) writeFileSync(join(temporal, nombre), readFileSync(join(app, 'src', nombre)));
const fuente = readFileSync(join(app, 'src/main.tsx'), 'utf8');
const corte = fuente.indexOf("const datos = JSON.parse(document.getElementById('datos')");
if (corte < 0) throw new Error('Cambió el arranque de main.tsx: revisa el adaptador SSR');
const ssr = fuente.slice(0, corte).replace("import './style.css';", '').replace('function App({ datos }', 'export function App({ datos }');
writeFileSync(join(temporal, 'vista.tsx'), ssr);
execFileSync(process.execPath, [join(app, 'node_modules/typescript/bin/tsc'), '--ignoreConfig', 'logica.ts', 'presentacion.tsx', 'vista.tsx', '--jsx', 'react-jsx', '--outDir', 'salida', '--target', 'ES2022', '--module', 'ESNext', '--moduleResolution', 'Bundler', '--skipLibCheck'], { cwd: temporal, stdio: 'inherit' });
for (const nombre of ['logica', 'presentacion', 'vista']) {
  const path = join(temporal, 'salida', nombre+'.js');
  writeFileSync(path, readFileSync(path, 'utf8').replace(/from ['"]\.\/(logica|presentacion)['"]/g, "from './$1.mjs'"));
  renameSync(path, join(temporal, 'salida', nombre+'.mjs'));
}
console.log(resolve(temporal, 'salida'));
