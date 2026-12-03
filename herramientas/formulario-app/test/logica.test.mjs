import test from 'node:test';
import assert from 'node:assert/strict';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
const { cumple, poner, obtener, reutilizable, efectivos, visibles } = await import(process.env.LOGICA_MODULO);
const { Inline, presentarBloque, valorDesdeLineas } = await import(process.env.PRESENTACION_MODULO);
test('ausente es distinto de null, false y desigualdad', () => {
  const neq = { todos: [{ clave: 'backend.gateway', op: '!=', valores: [null] }] };
  assert.equal(cumple(neq, {}), false);
  assert.equal(cumple(neq, { backend: { gateway: null } }), false);
  assert.equal(cumple(neq, { backend: { gateway: 'gateway' } }), true);
});
test('OR tipado y AND en la entrada del entorno', () => {
  const c = { todos: [{ clave: 'integraciones.gestion_usuarios', op: '=', valores: ['organizaciones', 'aplicacion'] }, { clave: 'devops.entornos.{nombre}.desplegar', op: '=', valores: [true] }] };
  const d = { integraciones: { gestion_usuarios: 'aplicacion' }, devops: { entornos: { qa: { desplegar: true }, prod: { desplegar: false } } } };
  assert.equal(cumple(c, d, 'qa'), true);
  assert.equal(cumple(c, d, 'prod'), false);
});
test('quitar respuesta conserva elecciones vecinas y no muta la entrada', () => {
  const d = { devops: { entornos: { qa: {}, prod: {} } } };
  const out = poner(d, 'devops.entornos.qa', undefined);
  assert.equal(obtener(out, 'devops.entornos.qa'), undefined);
  assert.deepEqual(obtener(out, 'devops.entornos.prod'), {});
  assert.deepEqual(obtener(d, 'devops.entornos.qa'), {});
});
test('solo se propone reutilización pública con formato adecuado', () => {
  assert.equal(reutilizable(['https://front.example.invalid'], false), true);
  assert.equal(reutilizable(['http://127.0.0.1:3000'], false), false);
  assert.equal(reutilizable(['https://front.example.invalid/ruta'], false), false);
  assert.equal(reutilizable('https://clerk.example.invalid', true), true);
});
test('los nombres libres no escriben sobre propiedades heredadas', () => {
  const d = poner({}, 'conexiones.__proto__.esquema', 'BaseFicticia');
  assert.equal(obtener(d, 'conexiones.__proto__.esquema'), 'BaseFicticia');
  assert.equal({}.esquema, undefined);
});
test('la propagación fija solo una acción compatible y no elige si ninguna lo es', () => {
  const campo = (clave, opciones, fijarSi = []) => ({ clave, opciones: opciones?.map(valor => ({ valor })), fijarSi });
  const datos = { stack: 'springboot', secciones: [{ fichas: [campo('devops.entornos', null)] }], mapas: [{ ruta: 'devops.entornos', campos: [
    campo('devops.entornos.{nombre}.imagen', ['construir', 'promover']),
    campo('devops.entornos.{nombre}.desplegar', [true, false], [{ cuando: { todos: [{ clave: 'devops.entornos.{nombre}.imagen', op: '=', valores: ['promover'] }] }, valor: true, causa: 'promover exige desplegar' }])
  ] }] };
  const uno = efectivos(datos, { devops: { infraestructura: 'jenkins-kubernetes', entornos: { qa: { desplegar: false } } } });
  assert.equal(obtener(uno.valores, 'devops.entornos.qa.imagen'), 'construir');
  const imposible = efectivos(datos, { devops: { infraestructura: 'jenkins-kubernetes', entornos: { qa: { imagen: 'construir' }, main: { desplegar: false } } } });
  assert.equal(obtener(imposible.valores, 'devops.entornos.main.imagen'), undefined);
  assert.match(uno.fijadas['devops.entornos.qa.imagen'], /compatible/);
  assert.doesNotMatch(JSON.stringify(uno.fijadas), /guía|REGLAS_GUIA|\b(?:B14|C05)\b/);
});
test('texto o lista: una línea exporta texto y varias exportan lista, sin sintaxis JSON', () => {
  assert.equal(valorDesdeLineas(' tr_ \n\n', true), 'tr_');
  assert.deepEqual(valorDesdeLineas('tr_\r\n\ntrg_\n', true), ['tr_', 'trg_']);
  assert.equal(valorDesdeLineas('\n  \n', true), '');
  assert.deepEqual(valorDesdeLineas('CLERK_SECRET_KEY'), ['CLERK_SECRET_KEY']);
  assert.deepEqual(JSON.parse(JSON.stringify({ prefijo_trigger: valorDesdeLineas('tr_\ntrg_', true) })), { prefijo_trigger: ['tr_', 'trg_'] });
});
test('títulos de opción: títulos en negrita contienen elementos code, sin acentos graves crudos', () => {
  for (const titulo of ['**Si eliges `[tr_, trg_]`:**', '**Si conservas lo detectado en tu código (por ejemplo, `tr_`):**']) {
    const html = renderToStaticMarkup(createElement(Inline, { texto: titulo }));
    assert.match(html, /^<strong>.*<code>.*<\/code>.*<\/strong>$/);
    assert.equal(html.includes('`'), false);
  }
  assert.equal(renderToStaticMarkup(createElement(Inline, { texto: '`**literal**`' })), '<code>**literal**</code>');
});
test('ejemplos y detección: ejemplo libre sin detección y literal detectado tienen títulos coherentes', () => {
  const etiqueta = 'Si conservas lo detectado en tu código (por ejemplo, `tr_`)';
  const bloque = { texto: '**' + etiqueta + ':** El prefijo identifica triggers.', etiqueta };
  const ejemplo = presentarBloque(bloque, null, true);
  assert.equal(ejemplo, '**Si eliges `tr_`:** Ejemplo de la ficha: El prefijo identifica triggers.');
  assert.doesNotMatch(ejemplo, /detectado|conservas/i);
  const detectado = presentarBloque(bloque, { valor: 'trg_', origen: 'sql/Triggers.dbcnb:8' }, true);
  assert.equal(detectado, '**Si conservas `trg_`:** **Detectado:** `sql/Triggers.dbcnb:8`. Ejemplo de la ficha: El prefijo identifica triggers.');
  const diferencias = presentarBloque(bloque, { valor: 'tr_', origen: 'sql/A.dbcnb:1', diferencias: [{ valor: 'trg_', origen: 'sql/B.dbcnb:2' }] }, true);
  assert.equal(diferencias, ejemplo);
});
const incondicional = { todos: [] };
const soloClerk = { todos: [{ clave: 'integraciones.autenticacion', op: '=', valores: ['clerk'] }] };
const fichaPrueba = (clave, visibleSi = incondicional, bloques = []) => ({ clave, visibleSi, bloques, opciones: null, fijarSi: [] });
test('dependientes y mapas: la clave dependiente de Clerk aparece, se oculta y queda inactiva si falta la referencia', () => {
  const datos = { stack: 'nextjs', secciones: [{ fichas: [fichaPrueba('integraciones.variables_autenticacion', soloClerk)] }], mapas: [] };
  assert.deepEqual(visibles(datos, { integraciones: { autenticacion: 'clerk' } }).claves, ['integraciones.variables_autenticacion']);
  assert.deepEqual(visibles(datos, { integraciones: { autenticacion: 'ninguna' } }).claves, []);
  assert.deepEqual(visibles(datos, {}).claves, []);
});
test('dependientes y mapas: una marca dentro de la ficha oculta solo el fragmento', () => {
  const datos = { stack: 'nextjs', secciones: [{ fichas: [fichaPrueba('proyecto.nombre', incondicional, [{ id: 'marca-interna', visibleSi: soloClerk }])] }], mapas: [] };
  assert.deepEqual(visibles(datos, { integraciones: { autenticacion: 'clerk' } }), { claves: ['proyecto.nombre'], fragmentos: ['marca-interna'] });
  assert.deepEqual(visibles(datos, { integraciones: { autenticacion: 'ninguna' } }), { claves: ['proyecto.nombre'], fragmentos: [] });
});
test('dependientes y mapas: añadir y quitar un entorno expande los campos de la entrada correcta', () => {
  const datos = { stack: 'springboot', secciones: [{ fichas: [fichaPrueba('devops.entornos')] }], mapas: [{ ruta: 'devops.entornos', campos: [fichaPrueba('devops.entornos.{nombre}.rama')] }] };
  const antes = { devops: { entornos: { qa: {} } } };
  const dos = poner(antes, 'devops.entornos.main', {});
  assert.deepEqual(visibles(datos, dos).claves, ['devops.entornos', 'devops.entornos.qa.rama', 'devops.entornos.main.rama']);
  const uno = poner(dos, 'devops.entornos.qa', undefined);
  assert.deepEqual(visibles(datos, uno).claves, ['devops.entornos', 'devops.entornos.main.rama']);
});
