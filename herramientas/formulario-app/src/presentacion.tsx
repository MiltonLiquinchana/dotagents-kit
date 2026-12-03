import type { Bloque, Deteccion, Valor } from './logica';

export function mostrar(valor: Valor | undefined): string {
  return valor === undefined ? '' : typeof valor === 'string' ? valor : JSON.stringify(valor);
}

/** Texto y código se interpretan también dentro de un título en negrita. */
export function Inline({ texto }: { texto: string }) {
  return <>{texto.split(/(`[^`]+`|\*\*[^*]+\*\*)/g).map((parte, i) =>
    parte.startsWith('`') ? <code key={i}>{parte.slice(1, -1)}</code>
      : parte.startsWith('**') ? <strong key={i}><Inline texto={parte.slice(2, -2)} /></strong>
        : parte)}</>;
}

export function valorDesdeLineas(texto: string, mixto = false): string | string[] {
  const lineas = texto.split(/\r?\n/).map(x => x.trim()).filter(Boolean);
  return mixto && lineas.length <= 1 ? lineas[0] ?? '' : lineas;
}

export function presentarBloque(bloque: Bloque, deteccion?: Deteccion | null, libre = false): string {
  let texto = bloque.texto;
  if (bloque.etiqueta?.startsWith('Dónde se ve') && /por ejemplo/i.test(texto)) {
    texto = texto.replace(/(:\*\*\s*)/, '$1Ejemplo de la ficha: ');
  }
  const literal = bloque.etiqueta?.startsWith('Si conservas') && /`([^`]+)`/.exec(bloque.etiqueta);
  if (libre && literal) {
    const detectado = deteccion && !deteccion.diferencias?.length;
    const titulo = detectado ? `Si conservas \`${mostrar(deteccion.valor)}\`` : `Si eliges \`${literal[1]}\``;
    const origen = detectado ? ` **Detectado:** \`${deteccion.origen}\`.` : '';
    texto = texto.replace(/^\*\*.+?:\*\*/, `**${titulo}:**${origen} Ejemplo de la ficha:`);
  }
  return texto;
}
