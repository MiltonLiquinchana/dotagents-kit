#!/usr/bin/env python3
"""Ejecuta todos los checkers del kit desde la raíz."""
from pathlib import Path
import subprocess
import sys


def main():
    directorio = Path(__file__).resolve().parent
    hubo_fallos = False
    for checker in sorted(directorio.glob("check-*.py")):
        print(f"\n{checker.name}", flush=True)
        resultado = subprocess.run([sys.executable, "-I", "-B", checker], cwd=directorio.parent)
        print(f"{checker.name}: exit {resultado.returncode}", flush=True)
        if resultado.returncode != 0:
            hubo_fallos = True
    return int(hubo_fallos)


if __name__ == "__main__":
    sys.exit(main())
