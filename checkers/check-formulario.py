#!/usr/bin/env python3
"""Comprueba el formulario compilado sin Node ni dependencias externas."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

CSP = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
EXTERNOS = (
    re.compile(r'''(?:src|href)\s*=\s*["']?(?:https?:|//)''', re.I),
    re.compile(r'''url\(\s*["']?(?:https?:|//)''', re.I),
    re.compile(r'@import', re.I),
)


def huella_fuentes(app):
    app = Path(app)
    obligatorios = ['package.json', 'package-lock.json', 'index.html', 'vite.config.ts']
    rutas = {app / nombre for nombre in obligatorios}
    configs = list(app.glob('tsconfig*.json'))
    archivos_src = [p for p in (app / 'src').rglob('*') if p.is_file()]
    if not configs or not archivos_src:
        raise ValueError('faltan tsconfig*.json o src/ del formulario')
    rutas.update(configs)
    rutas.update(archivos_src)
    h = sha256()
    for p in sorted(rutas, key=lambda p: p.relative_to(app).as_posix().encode('utf-8')):
        if p.is_symlink() or not p.resolve().is_relative_to(app.resolve()):
            raise ValueError('no se admiten enlaces en las fuentes del formulario')
        contenido = p.read_bytes()
        ruta = p.relative_to(app).as_posix().encode('utf-8')
        h.update(ruta + b'\0' + str(len(contenido)).encode('ascii') + b'\0' + contenido)
    return 'sha256:' + h.hexdigest()


class Metas(HTMLParser):
    def __init__(self):
        super().__init__()
        self.huellas = []
        self.politicas = []
        self.datos = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            if a.get('name') == 'formulario-fuente':
                self.huellas.append(a.get('content'))
            if a.get('http-equiv', '').lower() == 'content-security-policy':
                self.politicas.append(a.get('content'))
        if tag == 'script' and a.get('id') == 'datos' and a.get('type') == 'application/json':
            self.datos += 1


def comprobar(kit):
    kit = Path(kit)
    texto = (kit / 'herramientas/formulario.html').read_text(encoding='utf-8')
    metas = Metas()
    metas.feed(texto)
    if metas.huellas != [huella_fuentes(kit / 'herramientas/formulario-app')]:
        raise ValueError('formulario compilado desactualizado; avisa al mantenedor')
    if metas.politicas != [CSP]:
        raise ValueError('el formulario no lleva la CSP requerida')
    if metas.datos != 1:
        raise ValueError('se esperaba un único script application/json con id="datos"')
    if any(p.search(texto) for p in EXTERNOS):
        raise ValueError('el formulario contiene referencias a recursos externos')
    return texto, metas.huellas[0]


def main():
    try:
        _, huella = comprobar(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
    except (OSError, ValueError) as e:
        print(f'ERROR formulario: {e}', file=sys.stderr)
        return 1
    print(f'Formulario autocontenido y actualizado: {huella}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
