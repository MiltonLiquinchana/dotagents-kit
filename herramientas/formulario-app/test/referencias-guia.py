#!/usr/bin/env python3
"""Comprueba cada referencia de REGLAS_GUIA contra la guía vigente, sin ejecutar .agents."""
from pathlib import Path
import importlib.util
import json
import re
import sys


def comprobar(kit):
    kit = Path(kit)
    spec = importlib.util.spec_from_file_location('formulario_referencias', kit/'herramientas/formulario.py')
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    lineas = (kit/'guia-ia-preparar-proyecto.md').read_text().splitlines()
    principio = next(i+1 for i, s in enumerate(lineas) if s.startswith('## Paso 4 '))
    fin = next(i+1 for i, s in enumerate(lineas) if s.startswith('## Paso 5 '))
    vistas = {}
    for reglas in modulo.REGLAS_GUIA.values():
        for r in reglas:
            if r['id'] in vistas:
                assert vistas[r['id']]['lineas_guia'] == r['lineas_guia']
                continue
            m = re.fullmatch(r'(\d+)(?:–(\d+))?', r['lineas_guia'])
            assert m, r['id']+': rango inválido'
            a, b = int(m[1]), int(m[2] or m[1])
            assert principio < a <= b < fin, r['id']+': fuera del paso 4'
            cita = r['cita_guia']
            assert cita and cita in '\n'.join(lineas[a-1:b]), r['id']+': la cita ya no corresponde al rango'
            vistas[r['id']] = {'lineas_guia': r['lineas_guia'], 'cita_guia': cita}
    assert len(vistas) == 50
    return vistas


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    kit = Path(__file__).resolve().parents[3]
    try:
        datos = comprobar(kit)
        print(json.dumps(datos, ensure_ascii=False, indent=2))
        print('50/50 referencias de REGLAS_GUIA comprobadas contra el paso 4 vigente')
    except (AssertionError, OSError, ValueError) as e:
        print('ERROR referencias: '+str(e), file=sys.stderr)
        sys.exit(1)
