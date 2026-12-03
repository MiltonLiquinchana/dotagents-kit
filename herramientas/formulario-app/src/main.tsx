import { Fragment, useState } from 'react';
import type { ReactNode, Dispatch, SetStateAction } from 'react';
import { createRoot } from 'react-dom/client';
import { cumple, efectivos, instancias, obtener, permiteConstruir, poner, reutilizable } from './logica';
import type { Bloque, Datos, Deteccion, Ficha, Mapa, Valor, Valores } from './logica';
import { Inline, mostrar, presentarBloque, valorDesdeLineas } from './presentacion';
import './style.css';

function inline(text: string): ReactNode {
  return <Inline texto={text} />;
}
function Markdown({ texto }: { texto: string }) {
  const nodes: ReactNode[] = [], lines = texto.split('\n');
  let code: string[] | null = null, list: string[] = [], para: string[] = [];
  const flush = () => {
    if (para.length) { nodes.push(<p key={nodes.length}>{inline(para.join(' '))}</p>); para = []; }
    if (list.length) { nodes.push(<ul key={nodes.length}>{list.map((l, i) => <li key={i}>{inline(l)}</li>)}</ul>); list = []; }
  };
  for (const line of lines) {
    if (line.startsWith('```')) {
      flush();
      if (code) { nodes.push(<pre key={nodes.length}><code>{code.join('\n')}</code></pre>); code = null; }
      else code = [];
    } else if (code) code.push(line);
    else if (/^#{1,6} /.test(line)) { flush(); nodes.push(<h4 key={nodes.length}>{inline(line.replace(/^#+ /, ''))}</h4>); }
    else if (line.startsWith('- ')) { if (para.length) flush(); list.push(line.slice(2)); }
    else if (!line.trim()) flush();
    else if (list.length && /^\s+/.test(line)) list[list.length - 1] += ' ' + line.trim();
    else { if (list.length) flush(); para.push(line); }
  }
  flush();
  if (code) nodes.push(<pre key={nodes.length}>{code.join('\n')}</pre>);
  return <>{nodes}</>;
}
const igual = (a: Valor | undefined, b: Valor) => typeof a === typeof b && a === b;

function Bloques({ bloques, valores, nombre, deteccion, libre = false }: { bloques: Bloque[]; valores: Valores; nombre?: string; deteccion?: Deteccion | null; libre?: boolean }) {
  return <>{bloques.filter(b => cumple(b.visibleSi, valores, nombre)).map(b => {
    const text = presentarBloque(b, deteccion, libre);
    return <div key={b.id} className="bloque"><Markdown texto={text} /></div>;
  })}</>;
}

function Entradas({ mapa, elecciones, actualizar, setElecciones, renderCampo }: {
  mapa: Mapa; elecciones: Valores; actualizar: (ruta: string, v: Valor | undefined) => void;
  setElecciones: Dispatch<SetStateAction<Valores>>;
  renderCampo: (p: { f: Ficha; ruta?: string; nombre?: string; deteccion?: Deteccion | null; propuesta?: Valor }) => ReactNode;
}) {
    const [nuevoNombre, setNuevoNombre] = useState(''), [idCompartido, setIdCompartido] = useState('');
    const entries = obtener(elecciones, mapa.ruta);
    const names = entries && typeof entries === 'object' && !Array.isArray(entries) ? Object.keys(entries) : [];
    function agregar(name: string) {
      if (names.includes(name)) return;
      actualizar(mapa.ruta + '.' + name, mapa.tipoEntrada === 'mapa' ? {} : '');
      setNuevoNombre('');
    }
    function credenciales(separadas: boolean, ejemplo = false) {
      setElecciones(prev => names.reduce((p, n, i) => poner(p, mapa.ruta + '.' + n + '.credencial_kubeconfig', separadas ? (i === 0 ? 'kubeconfig-dev' : 'kubeconfig-main') : ejemplo ? 'jenkins-kubeconfig-file' : idCompartido), prev));
    }
    return <div className="mapa">
      <div className="mapa-acciones"><p>Añade los bloques que quieras declarar. Los nombres sugeridos no están seleccionados.</p>
        {mapa.entradasPropuestas.filter(p => !names.includes(p.nombre)).map(p => <button type="button" className="secundario" key={p.nombre} onClick={() => agregar(p.nombre)}>Añadir {p.nombre} <span className="muted">· propuesta</span></button>)}
        <label>Nombre de {mapa.tipoEntrada === 'mapa' ? 'la carpeta del entorno' : 'la conexión'}<input value={nuevoNombre} onChange={e => setNuevoNombre(e.target.value)} placeholder={mapa.tipoEntrada === 'mapa' ? 'qa' : 'datos_pruebas'} /></label>
        <button type="button" onClick={() => agregar(nuevoNombre)}>Añadir bloque</button>
        {mapa.ruta === 'conexiones' && <button type="button" className="secundario" onClick={() => actualizar(mapa.ruta, {})}>Elegir sin conexiones: {'{}'}</button>}
        {entries !== undefined && <button type="button" className="quitar" onClick={() => actualizar(mapa.ruta, undefined)}>Dejar el mapa sin contestar</button>}
      </div>
      {mapa.ruta === 'devops.entornos' && names.length > 0 && <div className="nota"><h4>Credenciales: compartir o separar</h4><p>Solo IDs, nunca valores. Si eliges uno de estos ejemplos, créala en Jenkins con exactamente este ID.</p><input aria-label="ID de credencial compartida" value={idCompartido} onChange={e => setIdCompartido(e.target.value)} placeholder="ID existente o nuevo" /><button type="button" className="secundario" onClick={() => credenciales(false)}>Compartir este ID</button><button type="button" className="secundario" onClick={() => credenciales(false, true)}>Usar ejemplo jenkins-kubeconfig-file</button>{names.length === 2 ? <button type="button" className="secundario" onClick={() => credenciales(true)}>Separar: kubeconfig-dev / kubeconfig-main</button> : <p>Para separar credenciales, elige un ID en el campo de cada entorno.</p>}</div>}
      {names.map(name => {
        const propuesta = mapa.entradasPropuestas.find(p => p.nombre === name);
        return <div className="entorno" key={name}><header><div><span className="etiqueta">{mapa.tipoEntrada === 'mapa' ? 'Entorno' : 'Conexión'}</span><h3>{name || '(nombre vacío)'}</h3></div><button type="button" className="quitar" onClick={() => actualizar(mapa.ruta + '.' + name, undefined)}>Quitar bloque</button></header>
          {mapa.campos.map(f => {
            const ruta = f.clave.replaceAll('{nombre}', name), key = ruta.split('.').at(-1)!;
            return <Fragment key={ruta}>{renderCampo({ f, ruta, nombre: name, deteccion: propuesta?.camposDetectados[ruta], propuesta: propuesta?.valoresPlantilla?.[key] })}</Fragment>;
          })}
        </div>;
      })}
      {entries !== undefined && names.length === 0 && <p className="mapa-vacio">Has elegido un mapa vacío: {'{}'}.</p>}
    </div>;
  }

function App({ datos }: { datos: Datos }) {
  const [elecciones, setElecciones] = useState<Valores>({});
  const [borradores, setBorradores] = useState<Record<string, string>>({});
  const [mensaje, setMensaje] = useState('');
  const estado = efectivos(datos, elecciones), valores = estado.valores;
  const actualizar = (ruta: string, v: Valor | undefined) => {
    setBorradores(prev => Object.fromEntries(Object.entries(prev).filter(([k]) => k !== ruta && !k.startsWith(ruta + '.'))));
    const rutas = datos.contexto.nodos_compartidos && ruta.startsWith('devops.nodos.') ? ['general', 'compilacion', 'docker'].map(n => 'devops.nodos.' + n) : [ruta];
    setElecciones(prev => rutas.reduce((p, r) => poner(p, r, v), prev));
  };
  const all = instancias(datos, valores).filter(x => cumple(x.ficha.visibleSi, valores, x.nombre));
  const controles = all.filter(x => !Object.hasOwn(estado.fijadas, x.ruta));
  const elegidas = controles.filter(x => obtener(elecciones, x.ruta) !== undefined).length;
  const respuestas = JSON.stringify({ version: 1, huella: datos.huella, valores: elecciones }, null, 2);
  const ratio = controles.length ? Math.round(elegidas / controles.length * 100) : 0;

  function cambiar(ruta: string, f: Ficha, value: string) {
    let v: Valor = value;
    if (f.tipo === 'entero' && /^-?\d+$/.test(value)) v = Number(value);
    if (f.tipo === 'lista_textos' || f.tipo === 'texto_o_lista') {
      setBorradores(prev => ({ ...prev, [ruta]: value }));
      setElecciones(prev => poner(prev, ruta, valorDesdeLineas(value, f.tipo === 'texto_o_lista')));
      return;
    }
    actualizar(ruta, v);
  }
  function reutilizar(ruta: string): { valor: Valor; origen: string; apto: boolean } | null {
    const match = /^devops\.entornos\.([^.]+)\.(cors_origenes|clerk_issuer_uri)$/.exec(ruta);
    if (!match) return null;
    const [, nombre, campo] = match, envs = obtener(elecciones, 'devops.entornos');
    const names = envs && typeof envs === 'object' && !Array.isArray(envs) ? Object.keys(envs) : [];
    const anteriores = names.slice(0, names.indexOf(nombre)).reverse().map(n => 'devops.entornos.' + n + '.' + campo);
    const local = campo === 'cors_origenes' ? 'backend.cors_origenes' : 'integraciones.clerk_issuer_uri';
    for (const origen of [...anteriores, local]) {
      const v = obtener(elecciones, origen);
      if (v !== undefined) return { valor: v, origen, apto: reutilizable(v, campo === 'clerk_issuer_uri') };
    }
    return null;
  }
  const nota = (ids: string[]) => <>{datos.avisos.filter(a => ids.includes(a.id) && cumple(a.cuando, valores)).map(a => <div key={a.id} className="nota"><Markdown texto={a.texto} /></div>)}</>;

  function Campo({ f, ruta = f.clave, nombre, deteccion, propuesta }: { f: Ficha; ruta?: string; nombre?: string; deteccion?: Deteccion | null; propuesta?: Valor }) {
    if (!cumple(f.visibleSi, valores, nombre)) return null;
    const elegido = obtener(elecciones, ruta), detection = deteccion ?? f.deteccion;
    const fijo = estado.fijadas[ruta], valorEfectivo = obtener(valores, ruta);
    const referencias = new Set(f.opciones?.flatMap(o => o.bloques) ?? []);
    const reuse = reutilizar(ruta), id = 'campo-' + ruta;
    const claseOrigen = detection ? detection.diferencias?.length ? 'Diferencias por resolver' : 'Detectado' : /registry|url|issuer|slack|jdk|project_key|base_de_datos.nombre|cors/.test(ruta) ? 'Hay que decidirlo' : 'Valor por defecto';
    const shared = datos.contexto.nodos_compartidos && ruta.startsWith('devops.nodos.') && ruta !== 'devops.nodos.general';
    return <article className={'ficha ' + (fijo ? 'fijada' : '')} id={id}>
      <div className="ficha-top"><span className="etiqueta">{f.agrupacion ?? 'Decisión'}</span><span className={'estado ' + (elegido !== undefined ? 'elegida' : '')}>{fijo ? 'Fijada por requisito' : elegido !== undefined ? 'Respondida' : 'Sin elegir'}</span></div>
      <h3><code>{ruta}</code></h3>
      <Bloques bloques={f.bloques.filter(b => !referencias.has(b.id))} valores={valores} nombre={nombre} deteccion={detection} libre={!f.opciones} />
      {detection ? <div className="deteccion"><strong>{claseOrigen}:</strong> <code>{mostrar(detection.valor)}</code><span className="origen">{detection.origen}</span>
        {!!detection.diferencias?.length && <ul>{detection.diferencias.map((d, i) => <li key={i}><code>{mostrar(d.valor)}</code> · {d.origen}</li>)}</ul>}
        {!fijo && !detection.diferencias?.length && <button type="button" className="secundario" onClick={() => actualizar(ruta, detection.valor)}>Conservar este dato detectado</button>}
      </div> : f.propuesta && f.tipo !== 'mapa' && <p className="propuesta"><strong>{claseOrigen}.</strong> Valor de plantilla, sin confirmar: <code>{mostrar(propuesta ?? f.propuesta.valor)}</code></p>}
      {fijo ? <div className="causa"><strong>{mostrar(valorEfectivo)}</strong><p>{fijo}</p>{elegido !== undefined && <button type="button" className="quitar" onClick={() => actualizar(ruta, undefined)}>Quitar mi elección anterior y aplicar el requisito</button>}</div> : shared ? <p>Se usa la etiqueta que elijas en <code>devops.nodos.general</code>; las tres fichas siguen disponibles arriba.</p> : <>
        {f.opciones ? <fieldset className="opciones"><legend>Elige una opción</legend>{f.opciones.filter(o => cumple(o.mostrarSi, valores, nombre) && !(o.valor === 'construir' && nombre && !permiteConstruir(valores, nombre))).map((o, i) => {
          const detectado = detection && !detection.diferencias?.length && igual(detection.valor, o.valor);
          return <label key={i} className={'opcion ' + (igual(elegido, o.valor) ? 'activa' : '')}>
            <input type="radio" name={ruta} checked={igual(elegido, o.valor)} onChange={() => actualizar(ruta, o.valor)} />
            <span><strong>{inline(detectado ? 'Si conservas `' + mostrar(o.valor) + '`' : o.titulo)}</strong>
              {detectado && <span className="origen">Detectado: {detection.origen}</span>}
              {o.aviso && <p className="aviso-ficha">{o.aviso}</p>}
              {o.ejemplo && <p className="ejemplo">Ejemplo de la ficha:</p>}
              <Bloques bloques={f.bloques.filter(b => o.bloques.includes(b.id)).map(b => ({ ...b, texto: b.texto.replace(/^\*\*.+?:\*\*\s*/, '') }))} valores={valores} nombre={nombre} />
            </span>
          </label>;
        })}</fieldset> : f.tipo !== 'mapa' && <div className="entrada">
          <label htmlFor={id + '-input'}>{datos.contexto.nodos_compartidos && ruta === 'devops.nodos.general' ? 'Etiqueta compartida por los tres nodos' : f.tipo === 'lista_textos' || f.tipo === 'texto_o_lista' ? 'Tu respuesta · un valor por línea' : 'Tu respuesta'}</label>
          {f.tipo === 'lista_textos' || f.tipo === 'texto_o_lista' ? <textarea id={id + '-input'} rows={3} value={borradores[ruta] ?? (Array.isArray(elegido) ? elegido.map(mostrar).join('\n') : mostrar(elegido))} placeholder="Un valor por línea" spellCheck={false} onChange={e => cambiar(ruta, f, e.target.value)} /> : <input id={id + '-input'} type="text" inputMode={f.tipo === 'entero' ? 'numeric' : 'text'} value={elegido === null ? '' : mostrar(elegido)} placeholder="Sin elegir" onChange={e => cambiar(ruta, f, e.target.value)} />}
          {f.admiteNull && <button type="button" className={'secundario ' + (elegido === null ? 'seleccionado' : '')} onClick={() => actualizar(ruta, null)}>Elegir null</button>}
          {ruta === 'backend.cors_origenes' && <button type="button" className="secundario" onClick={() => actualizar(ruta, [])}>Elegir lista vacía</button>}
          {f.tipo === 'lista_textos' && <small>Cada línea se devuelve como un elemento de la lista. Python comprobará su formato.</small>}
          {f.tipo === 'texto_o_lista' && <small>Una línea no vacía se devuelve como texto; dos o más, como lista. Las líneas vacías se omiten. Python comprobará su formato.</small>}
        </div>}
        {reuse && <div className="reutilizar"><p>Ya confirmaste <code>{mostrar(reuse.valor)}</code> en <code>{reuse.origen}</code>. El valor local corresponde al navegador en tu máquina; aquí corresponde al front desplegado o a su issuer.</p>{reuse.apto ? <button type="button" className="secundario" onClick={() => actualizar(ruta, reuse.valor)}>Reutilizar {mostrar(reuse.valor)}</button> : <p>Son valores locales, privados o de formato no reutilizable para este contexto. Escribe la respuesta de este entorno.</p>}</div>}
        {ruta === 'integraciones.variables_autenticacion' && obtener(valores, 'integraciones.gestion_usuarios') === 'organizaciones' && datos.stack === 'springboot' && <button type="button" className="secundario" onClick={() => actualizar(ruta, [...(Array.isArray(elegido) ? elegido : []), 'CLERK_DEFAULT_INVITER_USER_ID'])}>Añadir nombre opcional CLERK_DEFAULT_INVITER_USER_ID</button>}
        {elegido !== undefined && <button type="button" className="quitar" onClick={() => actualizar(ruta, undefined)}>Quitar mi elección</button>}
      </>}
    </article>;
  }

  async function copiar() {
    try { await navigator.clipboard.writeText(respuestas); setMensaje('Respuestas copiadas. Pégalas a la IA para validarlas.'); }
    catch { setMensaje('El navegador bloqueó el portapapeles. Selecciona y copia el JSON del área de texto.'); const a = document.getElementById('respuestas') as HTMLTextAreaElement; a.focus(); a.select(); }
  }
  function descargar() {
    const url = URL.createObjectURL(new Blob([respuestas], { type: 'application/json' })), a = document.createElement('a');
    a.href = url; a.download = 'respuestas.json'; a.click(); URL.revokeObjectURL(url);
    setMensaje('Entrega el archivo respuestas.json a la IA para validarlo.');
  }
  return <>
    <header className="cabecera"><a className="marca" href="#inicio"><span className="logo">d.</span> dotagents-kit</a><span className="local">Archivo local · sin conexión</span></header>
    <div className="layout"><aside><div className="indice"><span className="etiqueta">Tu configuración</span><strong>{datos.stack}</strong><nav><a href="#palabras">Antes de elegir</a>{datos.secciones.map((s, i) => <a key={s.ruta} href={'#seccion-' + s.ruta}><span>{String(i + 1).padStart(2, '0')}</span>{s.titulo}</a>)}<a href="#entregar">Devolver respuestas ↗</a></nav><div className="contador"><strong>{elegidas}</strong> de {controles.length} controles visibles con respuesta<div className="barra"><span style={{ width: ratio + '%' }} /></div><small>El validador Python comprobará lo pendiente.</small></div></div></aside>
    <main id="inicio"><section className="intro"><span className="etiqueta">Preparación del proyecto / paso 4</span><h1>Las decisiones,<br /><em>con su explicación.</em></h1><p>Revisa lo detectado, elige qué conservar y completa lo que falta. Cada ficha explica para qué sirve tu decisión y qué puedes cambiar después.</p><div className="intro-notas"><span>01 · Ninguna opción premarcada</span><span>02 · Respuestas con tu elección</span><span>03 · Python valida al devolverlas</span></div></section>
    <section id="palabras" className="glosario"><span className="etiqueta">Antes de empezar</span><h2>Palabras que usan estas fichas</h2><Bloques bloques={datos.glosario.filter(b => !b.texto.startsWith('# ') && b.etiqueta !== 'Palabras que usan estas fichas')} valores={valores} /><div className="nota">Introduce solo nombres de variables e IDs de credenciales. Nunca sus valores. Las respuestas permanecen en esta pestaña; si la cierras o recargas tendrás que volver a elegir.</div></section>
    {!!datos.contexto.observaciones?.length && <section className="contexto"><h2>Lo observado en tu proyecto</h2>{datos.contexto.observaciones.map((o, i) => <p key={i}>{o.mensaje} {o.origen && <code>{o.origen}</code>}</p>)}</section>}
    {datos.secciones.map((s, i) => <section key={s.ruta} id={'seccion-' + s.ruta} className="seccion"><header className="seccion-titulo"><span>{String(i + 1).padStart(2, '0')}</span><div><span className="etiqueta">Sección del proyecto</span><h2>{s.titulo}</h2></div></header>
      {s.ruta === 'documentacion' && <div className="nota">Open Notebook es obligatorio para las tareas. Sus tres opciones de modelo quedan en null; podrás fijarlas más adelante. No hace falta comprobar su conexión desde este formulario.</div>}
      {s.fichas.map(f => {
        const mapa = datos.mapas.find(m => m.ruta === f.clave);
        return <Fragment key={f.clave}>{Campo({ f })}{mapa && cumple(mapa.visibleSi, valores) && <Entradas mapa={mapa} elecciones={elecciones} actualizar={actualizar} setElecciones={setElecciones} renderCampo={Campo} />}</Fragment>;
      })}
      {s.ruta === 'integraciones' && nota(datos.stack === 'mysql' ? ['S05'] : ['BF03', 'BF04', 'BF05'])}
    </section>)}
    <section className="entregar" id="entregar"><span className="etiqueta">Último paso aquí</span><h2>Devuelve tus respuestas.</h2><p>Pega el JSON a la IA o indícale la ruta del archivo descargado. Python comprobará las respuestas y la IA preguntará solo lo pendiente. Después revisarán juntos la configuración.</p><div className="botonera"><button type="button" onClick={copiar}>Copiar respuestas</button><button type="button" className="secundario" onClick={descargar}>Descargar respuestas.json</button></div><p aria-live="polite">{mensaje}</p><label htmlFor="respuestas">JSON de respaldo · selecciona y copia si el portapapeles está bloqueado</label><textarea id="respuestas" value={respuestas} readOnly spellCheck={false} rows={12} />{nota(datos.stack === 'nextjs' ? ['C11', 'BF07', 'F03'] : datos.stack === 'springboot' ? ['C11', 'BF07', 'B18', 'B19'] : ['C11'])}<p className="muted">Este formulario no comprueba instalaciones ni da por validada la configuración. La confirmación final sigue en el chat.</p></section>
    <footer>dotagents-kit <span>Decisiones explícitas. Instrucciones adaptadas a tu proyecto.</span></footer>
    </main></div>
  </>;
}

const datos = JSON.parse(document.getElementById('datos')?.textContent ?? '{}') as Partial<Datos>;
createRoot(document.getElementById('root')!).render(datos.version === 1 && datos.secciones ? <App datos={datos as Datos} /> : <main className="sin-datos"><h1>Prepara tu formulario.</h1><p>Este archivo es la base compilada. La IA generará una copia para tu proyecto con su detección y sus fichas.</p><code>formulario.py generar --sources … --detectado … --salida …</code></main>);
