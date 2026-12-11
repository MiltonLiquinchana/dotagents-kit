#!/usr/bin/env python3
"""Genera proyectos desde fixtures y comprueba sus workflows."""

import argparse
import ast
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


CHECKERS = Path(__file__).resolve().parent
CARPETAS = {"back": "springboot-back", "front": "nextjs-front", "sql": "mysql-sql"}
COMPARACION = "python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md"
CODIGO = re.compile(r"`([^`\n]+)`")
# Una cerca se cierra con el mismo carácter repetido al menos tantas veces como al abrir.
OCULTO = re.compile(
    r"<!--.*?(?:-->|\Z)|"
    r"^[ \t]*(?P<cerca>(?P<marca>[`~])(?P=marca){2,})[^\n]*\n"
    r".*?(?:^[ \t]*(?P=cerca)(?P=marca)*[ \t]*$|\Z)", re.M | re.S,
)
CIERRE = re.compile(
    r"bash \.agents/scripts/preflight\.sh --workflow ([\w-]+) --fase cierre"
    r"(?: --dato [a-z_][a-z0-9_]*=[^\s=]+)*(?: --plan [^\s]+)?"
)


def texto_visible(ruta):
    texto = OCULTO.sub("", ruta.read_text(encoding="utf-8"))
    bloques = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if (linea and bloques and bloques[-1] and not bloques[-1].startswith("#")
                and not re.match(r"\d+\.\s|#|- |\|", linea)):
            bloques[-1] += " " + linea
        else:
            bloques.append(linea)
    return "\n".join(bloques)


def gestion_usuarios(workflows, stack):
    texto = texto_visible(workflows / "add-user-management.md")
    inicio = re.search(r"^1\.\s", texto, re.M)
    fin = re.search(r"^## Según el veredicto\s*$", texto, re.M)
    if not inicio or not fin or inicio.start() >= fin.start():
        raise ValueError("falta el primer paso numerado o el encabezado «Según el veredicto»")
    pasos = texto[inicio.start():fin.start()]
    nombre = "sql-writer" if stack == "sql" else "file-writer"
    escritor = rf"(?<![\w-]){nombre}(?![\w-])"
    primero = re.search(escritor, pasos)
    if not primero:
        raise ValueError(f"falta {nombre} en los pasos")
    patron_limite = (re.compile(r"^\d+\. La fase de pruebas\b", re.M | re.I)
                    if stack == "sql" else re.compile(r"\bgit add -N\b"))
    limite = patron_limite.search(pasos, primero.end())
    if not limite:
        raise ValueError(f"falta el comienzo del paso de pruebas o del diff después de {nombre}")
    escrituras = {
        "back": escritor + r"|(?<![\w-])devops-engineer`?[ \t]+en modo generar\b",
        "front": escritor,
        "sql": escritor + r"|Añade la celda de semillas aprobada\b",
    }
    antes = pasos[:limite.start()]
    ultima = max(m.end() for m in re.finditer(escrituras[stack], antes))
    prefijo = COMPARACION.split()
    for orden in CODIGO.finditer(antes):
        if orden.start() < ultima or orden[1].split()[:len(prefijo)] != prefijo:
            continue
        try:
            argumentos = shlex.split(orden[1])
        except ValueError:
            continue
        if "--solo-plan" not in argumentos:
            return True, "compara el árbol tras la escritura de producción"
    return False, "falta la comparación del árbol entre la última escritura y las pruebas o el diff"


def exclusiones_del_preflight(ruta):
    try:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    except SyntaxError as error:
        raise ValueError(f"preflight.py inválido en la línea {error.lineno}: {error.msg}") from error
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.If) or not isinstance(nodo.body[0], ast.Expr):
            continue
        if ast.unparse(nodo.body[0]) == "self.control_ejecucion()":
            condicion = nodo.test
            es_conjuncion = isinstance(condicion, ast.BoolOp) and isinstance(condicion.op, ast.And)
            terminos = condicion.values if es_conjuncion else [condicion]
            return {m[1] for termino in terminos
                    if (m := re.fullmatch(r"self\.workflow != '([\w-]+)'", ast.unparse(termino)))}
    raise ValueError("falta el if inmediatamente anterior a self.control_ejecucion() en preflight.py")


def preflight_de_cierre(workflows, stack):
    excluidos = exclusiones_del_preflight(workflows.parent / "scripts/preflight.py")
    referencia = texto_visible(workflows / "references/ejecutar-fase.md")
    oraciones = [(frase, parrafo) for parrafo in referencia.splitlines()
                 for frase in re.split(r"(?<=[.!?])\s+", parrafo)
                 if re.search(r"\bpreflight\s+de\s+cierre\b", frase, re.I)]
    if not oraciones:
        return False, "se encontraron 0 oraciones sobre el preflight de cierre"
    if len(oraciones) > 1:
        raise ValueError(f"se encontraron {len(oraciones)} oraciones sobre el preflight de cierre")

    frase, parrafo = oraciones[0]
    archivos = list(workflows.glob("*.md"))
    esperados = {ruta.stem for ruta in archivos for orden in CODIGO.finditer(texto_visible(ruta))
                 if (m := CIERRE.fullmatch(orden[1])) and m[1] == ruta.stem} - excluidos
    citados = {ruta.stem for ruta in archivos
               if re.search(r"(?<![\w-])" + re.escape(ruta.stem) + r"(?![\w-])", frase)}
    if citados != esperados:
        return False, f"la frase cita {sorted(citados)} y el cierre figura en {sorted(esperados)}"
    if not re.search(r"\bel orquestador\s+comprueba\s+la\s+tabla\b", parrafo, re.I):
        return False, "el párrafo omite la comprobación de la tabla por el orquestador"
    return True, f"la frase cita {sorted(esperados)} y el párrafo exige la comprobación del orquestador"


CASOS = {
    "gestion-usuarios-compara-arbol": (gestion_usuarios, ("back", "front", "sql")),
    "preflight-de-cierre": (preflight_de_cierre, ("back", "front", "sql")),
}
BLOQUEANTES = {"gestion-usuarios-compara-arbol", "preflight-de-cierre"}


class Analizador(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, f"error de uso: {message}\n")


def ejecutar_variante(kit, comprobar, stack, fixture):
    generador = kit / "sources" / CARPETAS[stack] / ".agents" / "actualizar.py"
    with TemporaryDirectory() as tmp:
        proyecto = Path(tmp).resolve()
        agents = proyecto / ".agents"
        agents.mkdir()
        shutil.copyfile(fixture, agents / "stack.yaml")
        proceso = subprocess.run(
            [sys.executable, "-I", "-B", generador, "--kit", kit, "--proyecto", proyecto, "--si"],
            cwd=proyecto, capture_output=True, text=True,
        )
        if proceso.returncode:
            diagnostico = proceso.stderr.strip() or proceso.stdout.strip()
            detalle = diagnostico.splitlines()[0] if diagnostico else "sin diagnóstico"
            raise ValueError(f"generación con exit {proceso.returncode}: {detalle}")
        return comprobar(agents / "workflows", stack)


def ejecutar_caso(kit, nombre, stack):
    comprobar, _ = CASOS[nombre]
    fixtures = sorted((CHECKERS / "fixtures").glob(f"{stack}-*.yaml"))
    if not fixtures:
        raise ValueError(f"no hay variantes para {stack}")
    fallo = None
    for fixture in fixtures:
        try:
            pasa, motivo = ejecutar_variante(kit, comprobar, stack, fixture)
        except (OSError, ValueError) as error:
            raise ValueError(f"(variante {fixture.stem}) {error}") from error
        if not pasa and fallo is None:
            fallo = f"(variante {fixture.stem}) {motivo}"
    return (False, fallo) if fallo else (True, motivo)


def main():
    parser = Analizador(description=__doc__, allow_abbrev=False)
    parser.add_argument("--kit", type=Path, default=CHECKERS.parent, help="raíz del kit que se genera")
    parser.add_argument("--caso", choices=CASOS, help="selecciona un caso")
    parser.add_argument("--stack", choices=CARPETAS, help="selecciona un stack")
    parser.add_argument("--listar", action="store_true", help="muestra los pares de caso y stack")
    args = parser.parse_args()
    seleccion = [(nombre, stack) for nombre, (_, stacks) in CASOS.items() for stack in stacks
                 if (not args.caso or args.caso == nombre) and (not args.stack or args.stack == stack)]
    if not seleccion:
        parser.error("ningún caso corresponde a los filtros")
    if args.listar:
        for nombre, stack in seleccion:
            print(f"{nombre} [{stack}]")
        return 0

    fallo = False
    for nombre, stack in seleccion:
        try:
            pasa, motivo = ejecutar_caso(args.kit.resolve(), nombre, stack)
        except (OSError, ValueError) as error:
            print(f"error: {nombre} [{stack}]: {error}", file=sys.stderr)
            return 2
        print(f"{nombre} [{stack}] {'PASA' if pasa else 'FALLA'}: {motivo}")
        if not pasa and (args.caso or nombre in BLOQUEANTES):
            fallo = True
    return int(fallo)


if __name__ == "__main__":
    sys.exit(main())
