#!/usr/bin/env python3
"""Pruebas del formulario. Toda ejecución de .agents y toda mutación ocurre dentro del TMP propio."""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
KIT = Path(__file__).resolve().parents[3]
APP = KIT/'herramientas/formulario-app'
STACKS = {'springboot': 'springboot-back', 'nextjs': 'nextjs-front', 'mysql': 'mysql-sql'}


def importar(path, nombre):
    spec = importlib.util.spec_from_file_location(nombre, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Pruebas:
    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='formulario-k4-', dir=os.environ.get('TMPDIR')))
        self.entorno = {**os.environ, 'TMPDIR': str(self.tmp), 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}
        self.registro = []
        self.mod = importar(KIT/'herramientas/formulario.py', 'formulario_pruebas')
        self.copia = self.tmp/'kit'
        self.copiar_kit()
        print('TMP de pruebas: '+str(self.tmp), flush=True)
        self.modulos = Path(self.orden('compilar-modulos', ['node', str(APP/'test/modulos.mjs')], cwd=APP).stdout.strip())
        self.cats, self.detecciones, self.respuestas, self.salidas = {}, {}, {}, {}
        for stack, folder in STACKS.items():
            sources = self.copia/'sources'/folder/'.agents'
            cat = self.mod.Catalogo(sources)
            detectado = {'version': 1, 'stack': stack, 'contexto': {}, 'claves': {}}
            clave = 'backend.java' if stack == 'springboot' else 'frontend.version' if stack == 'nextjs' else 'base_de_datos.nombre'
            detectado['claves'][clave] = {'valor': self.mod.obtener(cat.modelo, clave), 'origen': 'archivo-ficticio.txt:1'}
            dpath = self.guardar('detectado-'+stack, detectado)
            cat = self.mod.Catalogo(sources, detectado)
            data = copy.deepcopy(cat.modelo)
            for k in cat.constantes:
                self.quitar(data, k)
            if stack == 'mysql':
                lineas = self.guardar('texto-lista', {'texto': 'tr_\ntrg_'})
                data['nomenclatura']['prefijo_trigger'] = json.loads(self.node('convertir-texto-lista', 'lineas', lineas).stdout)
                assert data['nomenclatura']['prefijo_trigger'] == ['tr_', 'trg_']
                data['conexiones'] = {}
            self.cats[stack], self.detecciones[stack] = cat, dpath
            self.respuestas[stack] = {'version': 1, 'huella': self.mod.huella(sources, dpath, self.mod.compilado()[1]), 'valores': data}

    def guardar(self, name, data):
        path = self.tmp/(name+'.json')
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
        return path

    def orden(self, name, cmd, cwd=KIT, esperado=0):
        r = subprocess.run([str(x) for x in cmd], cwd=cwd, env=self.entorno, capture_output=True, text=True)
        entrada = {'caso': name, 'cmd': [str(x) for x in cmd], 'cwd': str(cwd), 'codigo': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
        self.registro.append(entrada)
        (self.tmp/'resultados.json').write_text(json.dumps(self.registro, ensure_ascii=False, indent=2)+'\n')
        assert r.returncode == esperado, f'{name}: esperado {esperado}, obtenido {r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}'
        return r

    def node(self, name, orden, data, respuestas=None):
        cmd = ['node', APP/'test/evaluar.mjs', self.modulos, orden, data]
        if respuestas:
            cmd.append(respuestas)
        return self.orden(name, cmd)

    def cli(self, name, orden, stack, respuestas=None, esperado=0, kit=None, detectado=None, sources=None, salida=None):
        kit = kit or self.copia
        sources = sources or kit/'sources'/STACKS[stack]/'.agents'
        cmd = ['python3', '-I', '-B', kit/'herramientas/formulario.py', orden, '--sources', sources]
        if orden != 'visibles':
            cmd += ['--detectado', detectado or self.detecciones[stack]]
        if respuestas is not None:
            cmd += ['--respuestas', self.guardar(name, respuestas) if isinstance(respuestas, dict) else respuestas]
        if salida is not None:
            cmd += ['--salida', salida]
        return self.orden(name, cmd, esperado=esperado)

    def copiar_kit(self):
        archivos = subprocess.check_output(['git', 'ls-files', '-z', '--', 'sources'], cwd=KIT, env=self.entorno).decode().split('\0')
        self.hashes = {}
        for name in filter(None, archivos):
            p = Path(name)
            if (any(x in {'account', '.codex', '.claude', '.opencode', '.aws', '.vscode', '.idea'} for x in p.parts)
                or p.name.startswith(('.env', 'application-feature.', 'kubeconfig', 'secret'))
                or p.name in {'mcp_config.json', '.claude.json', 'opencode.json', 'settings.json', 'settings.local.json'}):
                continue
            src = KIT/p
            if src.is_symlink():
                assert src.resolve().is_relative_to(KIT/'sources') and src.resolve().name == 'sonarqube-gate.md'
            b = src.read_bytes()
            dst = self.copia/p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(b)
            self.hashes[name] = hashlib.sha256(b).hexdigest()
        archivos = [KIT/'herramientas/formulario.py', KIT/'herramientas/formulario.html']
        archivos += list((KIT/'checkers').glob('check-*.py'))
        archivos += [APP/x for x in ('package.json', 'package-lock.json', 'index.html', 'vite.config.ts')]
        archivos += list(APP.glob('tsconfig*.json')) + [p for p in (APP/'src').rglob('*') if p.is_file()]
        archivos += [KIT/n for n in ('AGENTS.md', 'README.md', 'manual-usuario.md', 'guia-ia-preparar-proyecto.md')]
        for src in archivos:
            dst = self.copia/src.relative_to(KIT)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    @staticmethod
    def quitar(data, path):
        partes = path.split('.')
        for p in partes[:-1]:
            data = data[p]
        data.pop(partes[-1], None)

    def paridad(self):
        fragmentos = (APP/'test/casos/fragmentos.md').read_text()
        assert '|' in fragmentos and fragmentos.count('<!-- si ') >= 3
        for stack, folder in STACKS.items():
            base = self.tmp/'paridad'/stack/'.agents'
            shutil.copytree(self.copia/'sources'/folder/'.agents', base)
            path = base/'config/claves.md'
            texto = path.read_text()
            texto = texto.replace('## proyecto.stack', fragmentos+'\n## proyecto.stack', 1)
            if stack == 'nextjs':
                with (base/'stack.yaml').open('a') as f:
                    f.write('\n'+(APP/'test/casos/nextjs/mapa.yaml').read_text())
                texto += '\n'+(APP/'test/casos/nextjs/mapa.md').read_text()
            path.write_text(texto)
            cat = self.mod.Catalogo(base)
            bloques = cat.campos['proyecto.nombre']['bloques']
            bloque_or = next(b for b in bloques if b['etiqueta'] == 'Prueba OR')
            ramas = [b for b in bloques if b['etiqueta'] == 'Prueba rama']
            assert len(bloque_or['visibleSi']['todos'][0]['valores']) == 2 and len(ramas) == 3
            data = self.guardar('catalogo-paridad-'+stack, cat.datos_html({}))
            juegos = sorted((APP/'test/casos'/stack).glob('*.json'))
            assert len(juegos) == 10
            for juego in juegos:
                valores = json.loads(juego.read_text())['valores']
                mapa = 'devops.entornos' if stack == 'springboot' else 'conexiones'
                assert self.mod.obtener(valores, mapa) is not self.mod.AUSENTE
                name = 'paridad-'+stack+'-'+juego.stem
                python = self.cli(name+'-python', 'visibles', stack, respuestas=juego, sources=base)
                ts = self.node(name+'-ts', 'visibles', data, juego)
                visible_python, visible_ts = json.loads(python.stdout), json.loads(ts.stdout)
                assert visible_python == visible_ts, name+': divergencia Python/TS'
                modelo = valores.get('integraciones', {}).get('gestion_usuarios')
                assert (bloque_or['id'] in visible_python['fragmentos']) == (modelo in ('organizaciones', 'aplicacion'))
                assert sum(b['id'] in visible_python['fragmentos'] for b in ramas) == (1 if modelo in ('ninguna', 'organizaciones', 'aplicacion') else 0)
                print(name+': claves y fragmentos iguales', flush=True)

    def validar(self):
        for stack, respuesta in self.respuestas.items():
            r = self.cli('a-completas-'+stack, 'validar', stack, respuesta)
            self.salidas[stack] = json.loads(r.stdout)
            assert set(self.salidas[stack]) == {'valores', 'quitadas', 'fijadas'}
        base = self.respuestas['springboot']
        def pendiente(name, cambiar, clave, motivo=None):
            d = copy.deepcopy(base)
            cambiar(d['valores'])
            r = self.cli(name, 'validar', 'springboot', d, esperado=1)
            lineas = [s for s in r.stdout.splitlines() if s.startswith('PENDIENTE '+clave+':')]
            assert len(lineas) == 1 and (motivo is None or motivo in lineas[0]), (name, r.stdout)
        pendiente('b-obligatoria', lambda d: self.quitar(d, 'documentacion.url_api'), 'documentacion.url_api', 'obligatoria vacía')
        pendiente('c-opcion', lambda d: self.mod.poner(d, 'backend.persistencia', 'opcion-ficticia'), 'backend.persistencia', 'fuera de opciones')
        pendiente('d-condicional', lambda d: self.quitar(d, 'nomenclatura.estrategia_fisica_jpa'), 'nomenclatura.estrategia_fisica_jpa', 'condicional activa')
        d = copy.deepcopy(base)
        d['valores']['backend']['persistencia'] = 'jdbc'
        r = self.cli('e-inactiva', 'validar', 'springboot', d)
        assert 'nomenclatura.estrategia_fisica_jpa' in json.loads(r.stdout)['quitadas']
        pendiente('f-detectada', lambda d: self.quitar(d, 'backend.java'), 'backend.java', 'detectada sin elegir')
        for archivo in ('claves', 'detectado'):
            copia = self.tmp/('mutacion-huella-'+archivo)
            shutil.copytree(self.copia, copia)
            detectado = self.tmp/('detectado-mutado-'+archivo+'.json')
            shutil.copyfile(self.detecciones['springboot'], detectado)
            path = copia/'sources/springboot-back/.agents/config/claves.md' if archivo == 'claves' else detectado
            with path.open('a') as f: f.write('\n')
            r = self.cli('g-huella-'+archivo, 'validar', 'springboot', base, esperado=1, kit=copia, detectado=detectado)
            assert len(r.stdout.splitlines()) == 1 and r.stdout.startswith('PENDIENTE huella:')
        invalido = self.tmp/'malformado.json'
        invalido.write_text('{')
        r = self.cli('h-json', 'validar', 'springboot', invalido, esperado=2)
        assert not r.stdout and 'JSON mal formado' in r.stderr
        for n, falso in enumerate(('sk_ejemplo_ficticio', 'X=ejemplo_ficticio')):
            pendiente('i-secreto-'+str(n), lambda d, falso=falso: self.mod.poner(d, 'integraciones.variables_autenticacion', [falso]), 'integraciones.variables_autenticacion', 'secreto')
        pendiente('j-desconocida', lambda d: self.mod.poner(d, 'backend.inexistente', True), 'backend.inexistente', 'desconocida')
        pendiente('k-dos-constructores', lambda d: self.mod.poner(d, 'devops.entornos.main.imagen', 'construir'), 'devops.entornos.main.imagen', 'como máximo un entorno')
        pendiente('l-promover-sin-desplegar', lambda d: self.mod.poner(d, 'devops.entornos.main.desplegar', False), 'devops.entornos.main.desplegar', 'combinación')
        for stack in STACKS:
            r = self.cli('m-sin-navegador-'+stack, 'validar', stack, {}, esperado=1)
            cat = self.cats[stack]
            esperadas = set(cat.rutas({}, potenciales=True))
            lineas = r.stdout.splitlines()
            assert lineas[-1].startswith('SOBRE esperado: ') and json.loads(lineas[-1].split(': ', 1)[1])['valores'] == {}
            obtenidas = {s.split(': ', 1)[0].removeprefix('PENDIENTE ') for s in lineas[:-1]}
            assert obtenidas == esperadas
        print('Validar (a–m): todas las salidas y motivos esperados, en una línea por clave', flush=True)

    def stack_yaml(self, stack, toy):
        cat, salida = self.cats[stack], self.salidas[stack]
        flat, quitadas = salida['valores'], salida['quitadas']
        padres, lineas, vacios = [], [], set()
        for raw in (cat.sources/'stack.yaml').read_text().splitlines():
            limpio = cat.llamar('texto_sin_comentario', raw)
            match = re.match(r'^( *)([\w.-]+):', limpio)
            if not match:
                lineas.append(raw)
                continue
            nivel, key = len(match[1]), match[2]
            while padres and padres[-1][0] >= nivel:
                padres.pop()
            path = '.'.join([p for _, p in padres]+[key])
            padres.append((nivel, key))
            if any(path == p or path.startswith(p+'.') for p in quitadas) or any(path.startswith(p+'.') for p in vacios):
                continue
            if path in flat:
                comentario = raw[len(limpio):]
                raw = match[1]+key+': '+json.dumps(flat[path], ensure_ascii=False)+(('  '+comentario) if comentario else '')
                if flat[path] == {}: vacios.add(path)
            lineas.append(raw)
        agents = toy/'.agents'
        agents.mkdir(parents=True)
        (agents/'stack.yaml').write_text('\n'.join(lineas)+'\n')
        fuente = (cat.sources/'actualizar.py').read_text().splitlines(keepends=True)
        fuente.insert(1, '# '+cat.modulo.CABECERA+'\n')
        (agents/'actualizar.py').write_text(''.join(fuente))

    def extremo(self):
        for stack in STACKS:
            toy = self.tmp/'proyectos'/stack
            self.stack_yaml(stack, toy)
            cmd = ['python3', '-I', '-B', '.agents/actualizar.py', '--kit', self.copia]
            self.orden('extremo-'+stack+'-simular', cmd+['--simular'], cwd=toy)
            self.orden('extremo-'+stack+'-si', cmd+['--si'], cwd=toy)
            lector = ['python3', '-B', '-E', '.agents/scripts/stack.py', 'validate'] if stack == 'mysql' else ['node', '.agents/scripts/stack.mjs', 'validate']
            self.orden('extremo-'+stack+'-validate', lector, cwd=toy)
            if stack == 'mysql':
                valores = self.mod.Catalogo(toy/'.agents').modelo
                assert valores['nomenclatura']['prefijo_trigger'] == ['tr_', 'trg_']
            print('Extremo a extremo '+stack+': simular / si / validate -> 0', flush=True)

    def generar(self):
        for stack, cat in self.cats.items():
            path = self.tmp/('formulario-'+stack+'.html')
            self.cli('generar-'+stack, 'generar', stack, salida=path)
            texto = path.read_text()
            script = re.search(r'<script type="application/json" id="datos">(.*?)</script>', texto, re.S)
            data = json.loads(script[1])
            assert '<' not in script[1] and data['glosario']
            fichas = [f for s in data['secciones'] for f in s['fichas']] + [f for m in data['mapas'] for f in m['campos']]
            for f in fichas:
                assert f['clave'] not in cat.constantes
                labels = {b['etiqueta'] for b in f['bloques']}
                assert {'En resumen', 'Dónde se ve en tu proyecto', 'Para qué se usa', 'Qué pasa si está mal', 'Cambiarla después'} <= labels, f['clave']
                assert all(r['causa'] and not re.search(r'REGLAS_GUIA|guía\s+[0-9]', r['causa']) for r in f['fijarSi'])
            catalogo = self.guardar('catalogo-render-'+stack, data)
            r = self.node('render-inicial-'+stack, 'render', catalogo)
            (self.tmp/('render-inicial-'+stack+'.html')).write_text(r.stdout)
            assert not re.search(r'<input[^>]*\bchecked(?:=|\s|>)|<option[^>]*\bselected(?:=|\s|>)', r.stdout)
            assert 'Palabras que usan estas fichas' in r.stdout
        cat = self.cats['springboot']
        d = json.loads(self.detecciones['springboot'].read_text())
        d['claves']['backend.persistencia'] = {'valor': 'jpa', 'origen': 'servicio-ficticio/build.gradle:9'}
        d['claves']['backend.group'] = {'valor': 'com.ficticio', 'origen': 'servicio-ficticio/build.gradle:2'}
        det = self.guardar('detectado-presentacion', d)
        cat = self.mod.Catalogo(cat.sources, d)
        datos = cat.datos_html({})
        r = self.node('presentacion-tres-casos', 'render', self.guardar('presentacion', datos))
        assert 'servicio-ficticio/build.gradle:9' in r.stdout
        assert 'Si eliges <code>jdbc</code>' in r.stdout and 'Ejemplo de la ficha:' in r.stdout
        assert 'Si conservas <code>com.ficticio</code>' in r.stdout
        assert 'Si eliges <code>' in r.stdout and 'Detectado:' in r.stdout
        d['claves']['backend.group']['valor'] = '</script>\u2028\u2029'
        det = self.guardar('detectado-escape', d)
        out = self.tmp/'escape.html'
        self.cli('generar-escape', 'generar', 'springboot', detectado=det, salida=out)
        texto = out.read_text()
        raw = re.search(r'<script type="application/json" id="datos">(.*?)</script>', texto, re.S)[1]
        assert '\\u003c/script>' in raw and '\\u2028' in raw and '\\u2029' in raw and '<' not in raw
        assert json.loads(raw)['version'] == 1
        copia = self.tmp/'app-desactualizada'
        shutil.copytree(self.copia, copia)
        with (copia/'herramientas/formulario-app/src/logica.ts').open('a') as f:
            f.write('\n// mutación solo en copia temporal\n')
        r = self.cli('generar-desactualizado', 'generar', 'springboot', kit=copia, salida=self.tmp/'no-generado.html', esperado=2)
        assert 'formulario compilado desactualizado; avisa al mantenedor' in r.stderr
        self.orden('checker-positivo', ['python3', '-I', '-B', KIT/'checkers/check-formulario.py'])
        r = self.orden('checker-negativo', ['python3', '-I', '-B', copia/'checkers/check-formulario.py', copia], esperado=1)
        assert 'desactualizado' in r.stderr
        print('Generar y checker: CSP, fichas, exclusiones, sin selección, P1, escape y mutación -> OK', flush=True)

    def integridad(self):
        assert all(hashlib.sha256((KIT/p).read_bytes()).hexdigest() == h for p, h in self.hashes.items())
        print(f'Integridad: {len(self.hashes)} archivos permitidos de sources sin cambios', flush=True)

    def ejecutar(self, solo_paridad=False):
        self.paridad()
        if not solo_paridad:
            self.validar()
            self.extremo()
            self.generar()
            referencias = importar(APP/'test/referencias-guia.py', 'referencias_pruebas').comprobar(KIT)
            self.guardar('referencias-guia', referencias)
            print('Referencias: 50/50 citas comprobadas', flush=True)
        self.integridad()
        print('Pruebas correctas. Evidencias: '+str(self.tmp/'resultados.json'), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--solo-paridad', action='store_true')
    args = p.parse_args()
    pruebas = None
    try:
        pruebas = Pruebas()
        pruebas.ejecutar(args.solo_paridad)
    except (AssertionError, OSError, ValueError) as e:
        print('ERROR: '+str(e), file=sys.stderr)
        if pruebas: print('Evidencias parciales: '+str(pruebas.tmp/'resultados.json'), file=sys.stderr)
        sys.exit(1)
