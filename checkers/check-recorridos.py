#!/usr/bin/env python3
"""Genera proyectos desde fixtures y comprueba sus workflows."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


CHECKERS = Path(__file__).resolve().parent
CARPETAS = {"back": "springboot-back", "front": "nextjs-front", "sql": "mysql-sql"}
COMPARACION = "python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md"


def gestion_usuarios(workflows, stack):
    texto = (workflows / "add-user-management.md").read_text(encoding="utf-8")
    inicio = re.search(r"^1\.\s", texto, re.M)
    fin = re.search(r"^## Según el veredicto\s*$", texto, re.M)
    if not inicio or not fin or inicio.start() >= fin.start():
        return False, "faltan los límites de los pasos numerados"
    pasos = texto[inicio.start():fin.start()]
    escrituras = {
        "back": [r"`file-writer`", r"`devops-engineer`\s+en modo generar"],
        "front": [r"`file-writer`"],
        "sql": [r"`sql-writer`", r"Añade la celda de semillas aprobada"],
    }
    ultima = 0
    for patron in escrituras[stack]:
        menciones = list(re.finditer(patron, pasos))
        if not menciones:
            return False, f"falta la escritura de producción correspondiente a {patron}"
        ultima = max(ultima, menciones[-1].end())

    patron_limite = r"^\d+\. La fase de pruebas\b" if stack == "sql" else r"\bgit add -N\b"
    limite = re.search(patron_limite, pasos, re.M)
    if not limite:
        return False, "falta el comienzo del paso de pruebas o del diff"
    # Ambas órdenes pueden estar en la misma línea. Se comparan posiciones en el texto.
    for orden in re.finditer(r"`([^`\n]+)`", pasos[ultima:limite.start()]):
        if orden[1].split() == COMPARACION.split():
            return True, "compara el árbol tras la escritura de producción"
    return False, "falta la comparación del árbol entre la última escritura y las pruebas o el diff"


def preflight_de_cierre(workflows, stack):
    referencia = (workflows / "references/ejecutar-fase.md").read_text(encoding="utf-8")
    oraciones = [frase for frase in re.split(r"(?<=[.!?])\s+|\n\s*\n", referencia)
                 if re.search(r"\bpreflight de cierre\b", frase, re.I)]
    if len(oraciones) != 1:
        return False, f"se encontraron {len(oraciones)} oraciones sobre el preflight de cierre"
    if "El preflight de cierre lo comprueba." in referencia:
        return False, "permanece la frase genérica sobre el preflight de cierre"

    archivos = list(workflows.glob("*.md"))
    esperados = {ruta.stem for ruta in archivos if "--fase cierre" in ruta.read_text(encoding="utf-8")}
    frase = oraciones[0]
    citados = set(re.findall(r"`(?:workflows/)?([a-z0-9-]+)(?:\.md)?`", frase))
    for ruta in archivos:
        if re.search(r"(?<![\w-])" + re.escape(ruta.stem) + r"(?![\w-])", frase):
            citados.add(ruta.stem)
    if citados != esperados:
        return False, f"la frase cita {sorted(citados)} y el cierre figura en {sorted(esperados)}"
    return True, f"la frase enumera {', '.join(sorted(esperados))}"


CASOS = {
    "gestion-usuarios-compara-arbol": (gestion_usuarios, ("back", "front", "sql")),
    "preflight-de-cierre": (preflight_de_cierre, ("back", "front", "sql")),
}
BLOQUEANTES = {"gestion-usuarios-compara-arbol", "preflight-de-cierre"}


class Analizador(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, f"error de uso: {message}\n")


def ejecutar_caso(kit, nombre, stack):
    comprobar, _ = CASOS[nombre]
    fixture = CHECKERS / "fixtures" / f"{stack}-{nombre}.yaml"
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
