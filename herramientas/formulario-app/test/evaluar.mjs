import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const [modulos, orden, archivo, respuestas] = process.argv.slice(2);
const datos = archivo ? JSON.parse(readFileSync(archivo, 'utf8')) : null;
if (orden === 'visibles') {
  const { visibles } = await import(pathToFileURL(join(modulos, 'logica.mjs')).href);
  console.log(JSON.stringify(visibles(datos, JSON.parse(readFileSync(respuestas, 'utf8')).valores)));
} else if (orden === 'render') {
  const { App } = await import(pathToFileURL(join(modulos, 'vista.mjs')).href);
  const { createElement } = await import('react');
  const { renderToStaticMarkup } = await import('react-dom/server');
  console.log(renderToStaticMarkup(createElement(App, { datos })));
} else if (orden === 'lineas') {
  const { valorDesdeLineas } = await import(pathToFileURL(join(modulos, 'presentacion.mjs')).href);
  console.log(JSON.stringify(valorDesdeLineas(datos.texto, true)));
} else throw new Error('Orden de prueba desconocida');
