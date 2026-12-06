#!/usr/bin/env python3
"""Compara los archivos declarados en el plan aprobado con el working tree (git).

Uso:
  python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md [--solo-plan] [--ignorar <prefijo>]...

Cómo funciona:
- Del plan extrae las rutas listadas como viñetas (listas con `-`, `*` o `n.`) bajo
  encabezados que mencionen archivos ("Archivos a crear o modificar",
  "Archivos afectados", ...). Una sección de objetos de base de datos ("Objetos de BD
  involucrados") nombra objetos, no rutas, y no se compara.
- Una viñeta normal declara una ruta (primera pareja de comillas invertidas).
  En `origen` → `destino` o `origen` -> `destino`, la última pareja es el destino:
  el origen debe desaparecer del árbol y figurar como R a ese destino o D.
  En una retirada con `git rm --cached` y una ruta, se exige D en el índice
  y que el archivo siga en disco. Las rutas excluidas o ignoradas se comprueban
  solo por existencia, sin abrirlas. Las operaciones explícitas no se omiten.
- Se reconocen extensiones, Dockerfile, Jenkinsfile, Makefile, Containerfile,
  gradlew y los ocultos .gitignore, .dockerignore, .cbmignore y .gitattributes.
- Las rutas bajo encabezados que mencionen "prueba" son permitidas, no obligatorias.
- --solo-plan valida que haya una sección de archivos con al menos una ruta;
  no consulta git y devuelve 0 si existe o 2 si falta.
- Del working tree obtiene `git status --porcelain=v1 -z --untracked-files=all` (incluye archivos sin seguimiento).
- Solo se cuentan los archivos del proyecto: se excluyen por defecto los prefijos
  `.agent-runs/` (carpeta de ejecución), `.agents/`, `.git/` y `node_modules/`, y los
  prefijos adicionales que se pasen con `--ignorar`.
- Falta alguno declarado: exit 1 con la lista. Sobra alguno no declarado: exit 1 con
  la lista. Si coincide: exit 0. Plan sin ninguna sección de archivos: exit 2.

El workflow lo ejecuta tras la escritura de archivos (front y back) o de notebooks
(base). Un archivo extra puede ser legítimo solo si lo añadió una enmienda del plan
aprobado; en ese caso el orquestador re-ejecuta este script con el plan ya enmendado.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

EXCLUIDOS = (".agent-runs/", ".agents/", ".git/", "node_modules/")
RUTA_BASE = re.compile(r"^[^`|]+?\.[A-Za-z][A-Za-z0-9]{1,9}$")
NOMBRES_SIN_EXTENSION = ("Dockerfile", "Jenkinsfile", "Makefile", "Containerfile", "gradlew")
OCULTOS = (".gitignore", ".dockerignore", ".cbmignore", ".gitattributes")
ENCABEZADO = re.compile(r"^(#{1,6})\s+(.*)$")
VINETA = re.compile(r"^\s*(?:[-*]|\d+\.)\s")


def es_ruta(ruta):
    """Decide si el texto entre tildes de una viñeta cuenta como ruta declarada."""
    if '*' in ruta or '?' in ruta:
        return False
    ultimo = ruta.split("/")[-1]
    if RUTA_BASE.match(ultimo):
        return True
    if ultimo in (*NOMBRES_SIN_EXTENSION, *OCULTOS):
        if ruta.endswith("/") or any(c in ruta for c in (" ", "|", "*", "?")):
            return False
        return True
    return False


def operaciones_del_plan(texto, ignoradas=None):
    operaciones, encabezados = [], []
    seccion, nivel = None, 0
    for numero, linea in enumerate(texto.splitlines(), 1):
        m = ENCABEZADO.match(linea)
        if m:
            profundidad, titulo = len(m[1]), m[2]
            if seccion is not None and profundidad > nivel:
                continue
            enc = titulo.lower()
            seccion = ('permitida' if "prueba" in enc or "regenera" in enc else 'obligatoria'
                       if "archivo" in enc else None)
            nivel = profundidad
            if seccion == 'obligatoria':
                encabezados.append(titulo)
            continue
        if seccion is None or not VINETA.match(linea):
            continue
        citas = list(re.finditer(r"`([^`]+)`", linea))
        if not citas:
            continue
        tipo, origen = 'normal', None
        if re.search(r'git\s+rm\s+--cached\b', linea):
            rutas = [m[1].strip() for m in citas if es_ruta(m[1].strip())]
            ruta = rutas[-1] if rutas else ''
            tipo = 'indice'
        elif len(citas) >= 2 and re.search(r'→|->', linea[citas[0].end():citas[-1].start()]):
            origen, ruta = citas[0][1].strip(), citas[-1][1].strip()
            tipo = 'renombre'
            if not es_ruta(origen):
                if ignoradas is not None:
                    ignoradas.append((citas[0][1], numero))
                continue
        else:
            ruta = citas[0][1].strip()
        if es_ruta(ruta):
            operaciones.append({'tipo': tipo, 'ruta': ruta, 'origen': origen,
                                'obligatoria': seccion == 'obligatoria'})
        elif ignoradas is not None:
            ignoradas.append((citas[-1][1] if tipo == 'renombre' else citas[0][1], numero))
    return operaciones, encabezados


def rutas_del_plan(texto):
    obligatorias, permitidas = set(), set()
    operaciones, encabezados = operaciones_del_plan(texto)
    for op in operaciones:
        target = obligatorias if op['obligatoria'] else permitidas
        target.add(op['ruta'])
        if op['origen']:
            target.add(op['origen'])
    return obligatorias, permitidas, encabezados


def estados_del_arbol():
    out = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        capture_output=True, text=True, check=True
    ).stdout
    return parsear_estados(out)


def parsear_estados(out):
    result = []
    entradas = iter(out.split("\0"))
    for entrada in entradas:
        if len(entrada) < 4:
            continue
        estado, ruta = entrada[:2], entrada[3:]
        origen = next(entradas, None) if 'R' in estado or 'C' in estado else None
        result.append({'estado': estado, 'ruta': ruta, 'origen': origen})
    return result


def rutas_del_arbol(ignorar):
    return {row['ruta'] for row in estados_del_arbol()
            if not any(row['ruta'].startswith(p) for p in (*EXCLUIDOS, *ignorar))}


def clase_ruta(ruta, ignorar):
    if any(ruta.startswith(p) for p in (*EXCLUIDOS, *ignorar)):
        return 'excluida'
    rc = subprocess.run(['git', 'check-ignore', '-q', '--', ruta]).returncode
    if rc not in (0, 1):
        raise ValueError('No se pudo comprobar si una ruta está ignorada.')
    return 'ignorada' if rc == 0 else None


def main():
    ap = argparse.ArgumentParser(
        description="Compara la lista de archivos del plan aprobado con git status."
    )
    ap.add_argument("plan", help="ruta del plan aprobado (RUN_DIR/approved-plan.md)")
    ap.add_argument(
        "--ignorar",
        action="append",
        default=[],
        help="prefijo de ruta a excluir del working tree (opcional, repetible)",
    )
    ap.add_argument("--solo-plan", action="store_true", help="valida las rutas del plan sin consultar git")
    args = ap.parse_args()

    plan = Path(args.plan)
    if not plan.is_file():
        print(f"FALLO: no existe el plan {args.plan}", file=sys.stderr)
        return 2
    rutas_plan, rutas_pruebas, encabezados = rutas_del_plan(plan.read_text(encoding="utf-8"))
    if args.solo_plan:
        ignoradas = []
        operaciones_del_plan(plan.read_text(encoding="utf-8"), ignoradas)
        for cita, numero in ignoradas:
            print(f"AVISO: viñeta ignorada (no es ruta de archivo): `{cita}` (l. {numero})")
    if not rutas_plan and not rutas_pruebas:
        if encabezados:
            for titulo in encabezados:
                print(f"FALLO: la sección `{titulo}` no tiene viñetas con una ruta entre tildes")
        else:
            print("FALLO: no hay sección de archivos en el plan")
            print("encabezados buscables: los que mencionen 'archivo'.")
        return 2

    fuera = sorted(r for r in rutas_plan | rutas_pruebas
                   if r.startswith(("/", "~")) or ".." in r.replace("\\", "/").split("/") or re.match(r"^[A-Za-z]:", r))
    if fuera:
        for ruta in fuera:
            print(f"FALLO: ruta fuera del repositorio en el plan: {ruta}")
        print("el plan solo lista rutas relativas a la raíz del repositorio; lo de otro repositorio va en texto, sin tildes.")
        return 2

    sufijo_ignorados = f"; ignorados: {', '.join(args.ignorar)}" if args.ignorar else ""
    if args.solo_plan:
        print(f"OK: el plan declara {len(rutas_plan)} archivos y {len(rutas_pruebas)} pruebas permitidas{sufijo_ignorados}")
        return 0

    operaciones, _ = operaciones_del_plan(plan.read_text(encoding="utf-8"))
    estados = estados_del_arbol()
    rutas_arbol = {row['ruta'] for row in estados
                   if not any(row['ruta'].startswith(p) for p in (*EXCLUIDOS, *args.ignorar))}
    especiales, errores = set(), []
    for op in operaciones:
        ruta, origen = op['ruta'], op['origen']
        if not op['obligatoria'] and ruta not in rutas_arbol:
            continue
        if op['tipo'] == 'renombre':
            especiales.update((ruta, origen))
            aplicado = any(('R' in row['estado'] and row['origen'] == origen and row['ruta'] == ruta)
                           or ('D' in row['estado'] and row['ruta'] == origen) for row in estados)
            if Path(origen).exists() or Path(origen).is_symlink() or not Path(ruta).exists() or not aplicado:
                errores.append('renombrado no aplicado: ' + origen + ' → ' + ruta)
        elif op['tipo'] == 'indice':
            especiales.add(ruta)
            if not Path(ruta).exists() or not any(row['ruta'] == ruta and row['estado'][0] == 'D' for row in estados):
                errores.append('retirada del índice no aplicada: ' + ruta)
        else:
            try:
                clase = clase_ruta(ruta, args.ignorar)
            except ValueError as e:
                print(f"FALLO: {e} ({ruta})", file=sys.stderr)
                return 2
            if clase:
                especiales.add(ruta)
                if Path(ruta).exists():
                    print(ruta + ': existe (' + clase + ')')
                else:
                    errores.append('falta ruta ' + clase + ': ' + ruta)
    faltan = sorted(rutas_plan - rutas_arbol - especiales)
    sobran = sorted(rutas_arbol - rutas_plan - rutas_pruebas)
    for error in errores:
        print('FALLO: ' + error)

    if faltan:
        print("FALLO: faltan archivos declarados en el plan:")
        for r in faltan:
            print(f"  - {r}")
    if sobran:
        print("FALLO: hay archivos no declarados en el plan:")
        for r in sobran:
            print(f"  - {r}")
    if not faltan and not sobran and not errores:
        print(f"OK: el árbol coincide con el plan ({len(rutas_plan)} archivos){sufijo_ignorados}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
