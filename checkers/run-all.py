#!/usr/bin/env python3
"""Ejecuta todos los checkers del kit desde la raíz."""
from pathlib import Path
import subprocess
import sys


def main():
    directorio = Path(__file__).resolve().parent
    checkers = sorted(directorio.glob("check-*.py"))
    if not checkers:
        print("error: no hay checkers", file=sys.stderr)
        return 2
    codigo = 0
    for checker in checkers:
        print(f"\n{checker.name}", flush=True)
        resultado = subprocess.run([sys.executable, "-I", "-B", checker], cwd=directorio.parent)
        print(f"{checker.name}: exit {resultado.returncode}", flush=True)
        # subprocess representa con un número negativo las terminaciones por señal.
        salida = resultado.returncode if resultado.returncode >= 0 else 128 - resultado.returncode
        codigo = max(codigo, salida)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
