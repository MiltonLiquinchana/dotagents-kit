import { mkdtempSync, renameSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';

const temporal = mkdtempSync(join(tmpdir(), 'formulario-logica-'));
execFileSync(process.execPath, ['node_modules/typescript/bin/tsc', '--ignoreConfig', 'src/logica.ts', 'src/presentacion.tsx', '--jsx', 'react-jsx', '--outDir', temporal, '--target', 'ES2022', '--module', 'ESNext', '--moduleResolution', 'Bundler', '--skipLibCheck'], { stdio: 'inherit' });
renameSync(join(temporal, 'logica.js'), join(temporal, 'logica.mjs'));
renameSync(join(temporal, 'presentacion.js'), join(temporal, 'presentacion.mjs'));
// React/React DOM ya son dependencias de la app. No instala nada para renderizar en Node.
symlinkSync(resolve('node_modules'), join(temporal, 'node_modules'), 'dir');
execFileSync(process.execPath, ['--test', 'test/logica.test.mjs'], { stdio: 'inherit', env: { ...process.env,
  LOGICA_MODULO: pathToFileURL(join(temporal, 'logica.mjs')).href,
  PRESENTACION_MODULO: pathToFileURL(join(temporal, 'presentacion.mjs')).href } });
