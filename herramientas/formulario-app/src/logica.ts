export type Escalar = string | number | boolean | null;
export type Valor = Escalar | Valor[] | { [key: string]: Valor };
export type Valores = { [key: string]: Valor };
export type Condicion = { todos: { clave: string; op: '=' | '!='; valores: Escalar[] }[] };
export type Bloque = { id: string; clase: string; texto: string; etiqueta: string | null; visibleSi: Condicion; origen: { archivo: string; linea: number } };
export type Deteccion = { valor: Valor; origen: string; diferencias?: { valor: Valor; origen: string }[] };
export type Ficha = {
  clave: string; tipo: string; admiteNull: boolean; bloques: Bloque[]; visibleSi: Condicion;
  deteccion: Deteccion | null; propuesta: { valor: Valor; claseOrigen: string; causa: string } | null;
  opciones: { valor: Escalar; titulo: string; bloques: string[]; ejemplo: boolean; detectado: { origen: string } | null; mostrarSi: Condicion; aviso?: string | null }[] | null;
  fijarSi: { cuando: Condicion; valor: Escalar; causa: string }[]; agrupacion: string | null;
};
export type Mapa = { ruta: string; tipoEntrada: string; campos: Ficha[]; visibleSi: Condicion;
  entradasPropuestas: { nombre: string; origen: string; camposDetectados: Record<string, Deteccion>; valoresPlantilla?: Valores }[] };
export type Datos = { version: number; stack: string; huella: Record<string, string>; contexto: { nodos_compartidos?: boolean | null; observaciones?: { mensaje: string; origen: string | null }[] };
  glosario: Bloque[]; secciones: { ruta: string; titulo: string; fichas: Ficha[] }[]; mapas: Mapa[];
  avisos: { id: string; texto: string; cuando: Condicion; origenRegla: string }[] };

export function obtener(data: Valores, ruta: string): Valor | undefined {
  let actual: Valor = data;
  for (const parte of ruta.split('.')) {
    if (actual === null || Array.isArray(actual) || typeof actual !== 'object' || !Object.hasOwn(actual, parte)) return undefined;
    actual = actual[parte];
  }
  return actual;
}
export function poner(data: Valores, ruta: string, valor: Valor | undefined): Valores {
  const out = structuredClone(data), partes = ruta.split('.');
  let actual = out;
  for (const p of partes.slice(0, -1)) {
    const v = actual[p];
    if (!Object.hasOwn(actual, p) || v === null || Array.isArray(v) || typeof v !== 'object') Object.defineProperty(actual, p, { value: {}, writable: true, configurable: true, enumerable: true });
    actual = actual[p] as Valores;
  }
  if (valor === undefined) delete actual[partes.at(-1)!];
  else Object.defineProperty(actual, partes.at(-1)!, { value: structuredClone(valor), writable: true, configurable: true, enumerable: true });
  return out;
}
export function cumple(c: Condicion, data: Valores, nombre?: string): boolean {
  return c.todos.every(t => {
    if (t.clave.includes('{nombre}') && nombre === undefined) return false;
    const v = obtener(data, t.clave.replaceAll('{nombre}', nombre ?? '{nombre}'));
    if (v === undefined) return false;
    const igual = t.valores.some(x => x === v);
    return t.op === '=' ? igual : !igual;
  });
}
export function instancias(datos: Datos, valores: Valores): { ficha: Ficha; ruta: string; nombre?: string }[] {
  const out: { ficha: Ficha; ruta: string; nombre?: string }[] = [];
  for (const s of datos.secciones) for (const ficha of s.fichas) {
    out.push({ ficha, ruta: ficha.clave });
    const mapa = datos.mapas.find(m => m.ruta === ficha.clave);
    if (!mapa) continue;
    const entries = obtener(valores, mapa.ruta);
    if (entries === null || Array.isArray(entries) || typeof entries !== 'object') continue;
    // Igual que rutas_concretas: primero cada campo, después cada nombre en orden de entrada.
    for (const campo of mapa.campos) for (const nombre of Object.keys(entries)) out.push({ ficha: campo, ruta: campo.clave.replaceAll('{nombre}', nombre), nombre });
  }
  return out;
}
export function efectivos(datos: Datos, elecciones: Valores): { valores: Valores; fijadas: Record<string, string> } {
  let valores = structuredClone(elecciones);
  const fijadas: Record<string, string> = {};
  function fijar(path: string, v: Valor, causa: string) {
    if (obtener(valores, path) === undefined) valores = poner(valores, path, v);
    fijadas[path] = causa;
  }
  for (let vuelta = 0; vuelta < 12; vuelta++) {
    const antes = JSON.stringify(valores);
    for (const { ficha, ruta, nombre } of instancias(datos, valores)) for (const r of ficha.fijarSi) {
      if (cumple(r.cuando, valores, nombre)) fijar(ruta, r.valor, r.causa);
    }
    const campos = instancias(datos, valores);
    for (const { ficha, ruta } of campos) {
      if (!ficha.opciones || obtener(valores, ruta) !== undefined || /^devops\.entornos\.[^.]+\.imagen$/.test(ruta)) continue;
      const restantes = ficha.opciones.filter(o => {
        const candidato = poner(valores, ruta, o.valor);
        return !campos.some(target => target.ficha.fijarSi.some(r => {
          const actual = obtener(valores, target.ruta);
          return actual !== undefined && actual !== r.valor && r.cuando.todos.some(t => t.clave.replaceAll('{nombre}', target.nombre ?? '{nombre}') === ruta) && cumple(r.cuando, candidato, target.nombre);
        }));
      });
      if (restantes.length === 1) fijar(ruta, restantes[0].valor, 'Único valor compatible con las opciones ya elegidas.');
    }
    // La tabla de combinaciones permite inferir la única gestión compatible con autenticación ninguna.
    if (datos.stack !== 'mysql' && obtener(valores, 'integraciones.autenticacion') === 'ninguna') fijar('integraciones.gestion_usuarios', 'ninguna', 'Sin autenticación no hay gestión de usuarios.');
    const envs = obtener(valores, 'devops.entornos');
    if (obtener(valores, 'devops.infraestructura') === 'jenkins-kubernetes' && envs && typeof envs === 'object' && !Array.isArray(envs)) {
      for (const nombre of Object.keys(envs)) {
        const base = 'devops.entornos.' + nombre;
        if (obtener(valores, base + '.imagen') === undefined) {
          const otroConstructor = Object.keys(envs).some(n => n !== nombre && obtener(valores, `devops.entornos.${n}.imagen`) === 'construir');
          const restantes = ['construir', 'promover'].filter(v => !(v === 'construir' && otroConstructor) && !(v === 'promover' && obtener(valores, base + '.desplegar') === false));
          if (restantes.length === 1) fijar(base + '.imagen', restantes[0], 'Única acción compatible con el resto de los entornos y la elección de despliegue.');
        }
        if (obtener(valores, base + '.imagen') === 'promover') fijar(base + '.desplegar', true, 'Promover requiere activar el despliegue.');
      }
    }
    if (antes === JSON.stringify(valores)) break;
  }
  return { valores, fijadas };
}
export function visibles(datos: Datos, elecciones: Valores): { claves: string[]; fragmentos: string[] } {
  const { valores, fijadas } = efectivos(datos, elecciones), claves: string[] = [], fragmentos: string[] = [];
  for (const { ficha, ruta, nombre } of instancias(datos, valores)) {
    if (!cumple(ficha.visibleSi, valores, nombre)) continue;
    if (Object.hasOwn(fijadas, ruta)) fragmentos.push('fijada:' + ruta); else claves.push(ruta);
    for (const b of ficha.bloques) if (cumple(b.visibleSi, valores, nombre)) fragmentos.push(b.id.replaceAll('{nombre}', nombre ?? '{nombre}'));
  }
  return { claves, fragmentos };
}
export function permiteConstruir(valores: Valores, nombre: string): boolean {
  const envs = obtener(valores, 'devops.entornos');
  return !envs || typeof envs !== 'object' || Array.isArray(envs) || !Object.keys(envs).some(n => n !== nombre && obtener(valores, `devops.entornos.${n}.imagen`) === 'construir');
}
export function reutilizable(v: Valor, issuer: boolean): boolean {
  if (issuer) {
    try { const u = new URL(String(v)); return typeof v === 'string' && u.protocol === 'https:' && !v.endsWith('/') && !u.username && !u.password && !u.search && !u.hash; } catch { return false; }
  }
  if (!Array.isArray(v) || v.length === 0) return false;
  return v.every(x => {
    if (typeof x !== 'string' || x !== x.trim() || x.endsWith('/')) return false;
    try {
      const u = new URL(x), h = u.hostname.replace(/^\[|\]$/g, '').toLowerCase();
      const ip = h.split('.').map(Number);
      const privado = h === 'localhost' || h.endsWith('.localhost') || h === '::1' || h === '::' || (h.includes(':') && /^(fc|fd|fe[89ab])/.test(h)) || (ip.length === 4 && (ip[0] === 0 || ip[0] === 10 || ip[0] === 127 || ip[0] === 169 && ip[1] === 254 || ip[0] === 172 && ip[1] >= 16 && ip[1] <= 31 || ip[0] === 192 && ip[1] === 168));
      return ['http:', 'https:'].includes(u.protocol) && u.pathname === '/' && !u.username && !u.password && !u.search && !u.hash && !privado;
    } catch { return false; }
  });
}
