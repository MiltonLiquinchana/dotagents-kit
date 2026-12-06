#!/usr/bin/env python3
"""Formulario local: generar, validar y visibles. Solo biblioteca estándar de Python 3.

Los contratos y decisiones de presentación se describen en el manual y en la guía (paso 4).
No ejecuta main de actualizar.py, no instala herramientas y no escribe en sources.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
KIT = Path(__file__).resolve().parent.parent
AUSENTE = object()

SIN_PARRAFO = 'La ficha no explica esta opción; revisa «Para qué se usa»'
NULABLES = {'git.rama_base', 'api_error.campo_codigo', 'backend.gateway',
    'backend.jdk_ruta_desarrollo', 'devops.slack_canal', 'devops.credencial_bd_pruebas',
    'documentacion.variable_password'}
RETIRADAS = {'herramientas.documentacion', 'sonarqube.project_key_patron',
    'devops.jdk_herramienta', 'devops.rama_despliegue', 'devops.entorno'}
SECRETO_LARGO = re.compile(r'(?=[A-Za-z0-9+/_-]{32,}\Z)(?=[A-Za-z0-9+/_-]*[A-Za-z])(?=[A-Za-z0-9+/_-]*[0-9])[A-Za-z0-9+/_-]+')


class ErrorFormulario(Exception):
    pass


def importar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def leer_json(ruta):
    def pares(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ErrorFormulario('JSON con claves duplicadas')
            out[k] = v
        return out
    def constante(_):
        raise ErrorFormulario('JSON con número no finito')
    def decimal(raw):
        value = float(raw)
        if not math.isfinite(value):
            raise ErrorFormulario('JSON con número no finito')
        return value
    try:
        return json.loads(Path(ruta).read_text(encoding='utf-8'), object_pairs_hook=pares, parse_constant=constante, parse_float=decimal)
    except (ValueError, RecursionError) as e:
        raise ErrorFormulario('JSON mal formado') from e


def igual(a, b):
    return type(a) is type(b) and a == b


def obtener(data, path, defecto=AUSENTE):
    for p in path.split('.'):
        if not isinstance(data, dict) or p not in data:
            return defecto
        data = data[p]
    return data


def poner(data, path, value):
    partes = path.split('.')
    for p in partes[:-1]:
        if not isinstance(data.get(p), dict):
            data[p] = {}
        data = data[p]
    data[partes[-1]] = copy.deepcopy(value)


def hojas(data, prefix=''):
    if isinstance(data, dict) and data:
        for k, v in data.items():
            yield from hojas(v, (prefix + '.' if prefix else '') + k)
    elif prefix:
        yield prefix, data


def motivo_secreto(valor: str, contexto: bool = False) -> str | None:
    if not isinstance(valor, str):
        return None
    s = valor.strip()
    if re.search(r'^(?:sk_|pk_|whsec_)', s):
        return 'prefijo sk_/pk_/whsec_'
    if SECRETO_LARGO.fullmatch(s):
        return 'cadena larga tipo token'
    if not contexto:
        return 'NOMBRE=valor' if '=' in s else None
    for nombre, value in re.findall(r'([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\S+)', s):
        value = value.strip('\"\'.,;:!?()[]{}')
        if (SECRETO_LARGO.fullmatch(value)
                or re.search(r'^(?:sk_|pk_|whsec_)', value)
                or re.search(r'pass|secret|token|key|pwd|credential', nombre, re.I)):
            return 'NOMBRE=valor con valor de token o nombre de credencial'
    return None


def parece_secreto(value):
    if isinstance(value, str):
        return motivo_secreto(value) is not None
    if isinstance(value, (list, dict)):
        return any(parece_secreto(v) for v in (value.values() if isinstance(value, dict) else value))
    return False


def clave_contexto_publica(clave):
    if not isinstance(clave, str) or len(clave) > 40 or motivo_secreto(clave):
        return '<clave omitida>'
    return clave


def primer_secreto_contexto(value, ruta='contexto'):
    if isinstance(value, str):
        motivo = motivo_secreto(value, contexto=True)
        return (ruta, motivo) if motivo else None
    if isinstance(value, dict):
        for clave, item in value.items():
            hallazgo = primer_secreto_contexto(item, ruta + '.' + clave_contexto_publica(clave))
            if hallazgo:
                return hallazgo
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hallazgo = primer_secreto_contexto(item, f'{ruta}[{index}]')
            if hallazgo:
                return hallazgo
    return None


def cond(*terms):
    return {'todos': list(terms)}


def term(key, value, op='='):
    return {'clave': key, 'op': op, 'valores': [value]}


def unir(*conds):
    out = []
    for c in conds:
        for t in c['todos']:
            if t not in out:
                out.append(t)
    return cond(*out)


def cumple(c, data, nombre=None, llamada=None):
    for t in c['todos']:
        if '{nombre}' in t['clave'] and nombre is None:
            return False
        key = t['clave'].replace('{nombre}', nombre or '{nombre}')
        actual = obtener(data, key)
        if actual is AUSENTE:
            return False
        coincide = any(igual(actual, v) for v in t['valores'])
        if coincide and t['op'] == '=' and llamada:
            raw = '|'.join(llamada('formato_escalar', v) for v in t['valores'])
            coincide = llamada('condicion_cumple', key, raw, {key: actual})
        if (t['op'] == '=' and not coincide) or (t['op'] == '!=' and coincide):
            return False
    return True


def url_valida(v, https=False, origen=False, sin_barra=False):
    if not isinstance(v, str) or v != v.strip() or (sin_barra and v.endswith('/')):
        return False
    try:
        u = urlsplit(v)
        return bool(u.hostname and u.scheme in (('https',) if https else ('http', 'https'))
            and not (u.username or u.password or u.query or u.fragment) and (not origen or u.path in ('', '/')))
    except ValueError:
        return False


def compilado(kit=KIT):
    checker = importar(Path(kit) / 'checkers/check-formulario.py', 'checker_formulario')
    try:
        return checker.comprobar(kit)
    except (ValueError, OSError) as e:
        raise ErrorFormulario(str(e)) from e


def huella(sources, detectado, app):
    result = {}
    for name, path in [('claves.md', sources/'config/claves.md'), ('stack.yaml', sources/'stack.yaml'),
        ('opciones.yaml', sources/'config/opciones.yaml'), ('requisitos.yaml', sources/'config/requisitos.yaml'),
        ('detectado.json', Path(detectado))]:
        result[name] = 'ausente' if name == 'requisitos.yaml' and not path.exists() else 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
    return {**result, 'app': app}


class Catalogo:
    def __init__(self, sources, detectado=None):
        self.sources = Path(sources).resolve()
        self.modulo = importar(self.sources/'actualizar.py', 'actualizar_formulario')
        self.modelo = self.llamar('cargar_stack', str(self.sources/'stack.yaml'))
        self.opciones = self.llamar('cargar_opciones', str(self.sources))
        self.requisitos = self.llamar('cargar_requisitos', str(self.sources), self.opciones)
        self.meta = self.llamar('extraer_condiciones', str(self.sources))
        self.stack = obtener(self.modelo, 'proyecto.stack')
        if self.stack not in REGLAS_GUIA:
            raise ErrorFormulario('stack no soportado')
        self.politica = {r['id']: r for r in REGLAS_GUIA[self.stack]}
        self.constantes, self.causas_constantes = {}, {}
        for r in self.politica.values():
            for key in r.get('conservar', []):
                value = obtener(self.modelo, key)
                if value is not AUSENTE:
                    self.constantes[key] = value
                    self.causas_constantes[key] = r['id']+': se conserva el valor de la plantilla'
            self.constantes.update(r.get('fijar', {}))
            for key in r.get('fijar', {}):
                self.causas_constantes[key] = r['id']+': los modelos opcionales quedan en null durante la preparación'
        self.deteccion = detectado or {'version': 1, 'stack': self.stack, 'contexto': {}, 'claves': {}}
        self.validar_deteccion()
        self.esquema, self.mapas, self.orden = {}, {}, []
        self.esquematizar(self.modelo)
        self.docs, self.glosario = self.leer_fichas()
        self.campos = {k: self.ficha(k, v) for k, v in self.esquema.items() if k not in self.constantes}
        for key, m in self.mapas.items():
            self.campos[key] = self.ficha(key+'.{nombre}', m['muestra'], mapa=key)
        for key in self.deteccion['claves']:
            if self.normal(key) not in self.campos:
                raise ErrorFormulario('detectado.json contiene una clave desconocida o excluida')

    def llamar(self, nombre, *args):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stderr(buf):
                return getattr(self.modulo, nombre)(*args)
        except (SystemExit, self.modulo.MarcaError, ValueError) as e:
            raise ErrorFormulario(f'{nombre}: {buf.getvalue().strip() or str(e)}') from e

    def normal(self, path):
        return self.llamar('normalizar_condicion', path)

    def validar_deteccion(self):
        d = self.deteccion
        if (not isinstance(d, dict) or set(d) != {'version', 'stack', 'contexto', 'claves'}
            or type(d['version']) is not int or d['version'] != 1 or d['stack'] != self.stack
            or not isinstance(d['contexto'], dict) or not isinstance(d['claves'], dict)):
            raise ErrorFormulario('detectado.json: se esperan version, stack, contexto y claves')
        allowed = {'hay_codigo', 'nombre_carpeta', 'pipeline_elegido', 'lock_elegido', 'notebooks_excluidos',
            'nodos_compartidos', 'observaciones', 'claves_heredadas'}
        for clave in d['contexto']:
            if clave not in allowed:
                raise ErrorFormulario('detectado.json: contexto: clave no admitida: '
                                      + clave_contexto_publica(clave))
        hallazgo = primer_secreto_contexto(d['contexto'])
        if hallazgo:
            ruta, motivo = hallazgo
            raise ErrorFormulario(f'detectado.json: {ruta}: parece un secreto ({motivo})')
        contexto = d['contexto']
        if ('hay_codigo' in contexto and type(contexto['hay_codigo']) is not bool
            or contexto.get('nodos_compartidos') is not None and type(contexto['nodos_compartidos']) is not bool
            or any(k in contexto and contexto[k] is not None and not isinstance(contexto[k], str)
                for k in ('nombre_carpeta', 'pipeline_elegido', 'lock_elegido'))
            or not isinstance(contexto.get('notebooks_excluidos', []), list)
            or any(not isinstance(x, str) for x in contexto.get('notebooks_excluidos', []))
            or not isinstance(contexto.get('observaciones', []), list)):
            raise ErrorFormulario('detectado.json: tipos de contexto inválidos')
        for observacion in contexto.get('observaciones', []):
            if (not isinstance(observacion, dict) or set(observacion) != {'tipo', 'mensaje', 'origen'}
                or observacion['tipo'] not in ('ausencia', 'comando_fallido', 'contexto', 'decision_previa')
                or not isinstance(observacion['mensaje'], str)
                or observacion['origen'] is not None and not isinstance(observacion['origen'], str)):
                raise ErrorFormulario('detectado.json: observación inválida')
        for key, entry in d['claves'].items():
            if not re.fullmatch(r'[\w-]+(?:\.[\w-]+)*', key) or not isinstance(entry, dict):
                raise ErrorFormulario('detectado.json: clave o entrada inválida')
            if not {'valor', 'origen'} <= set(entry) or set(entry) - {'valor', 'origen', 'diferencias'} or not isinstance(entry.get('diferencias', []), list):
                raise ErrorFormulario('detectado.json: cada clave necesita valor, origen y diferencias opcionales')
            for item in [entry] + entry.get('diferencias', []):
                if not isinstance(item, dict) or 'valor' not in item or not isinstance(item.get('origen'), str) or not re.fullmatch(r'.+:[1-9][0-9]*|.+ \(nombre\)', item['origen']):
                    raise ErrorFormulario('detectado.json: origen debe ser archivo:línea, o «ruta (nombre)» si se detectó por el nombre')
                if parece_secreto(item['valor']):
                    raise ErrorFormulario('detectado.json: usa nombres o IDs, nunca secretos')
        old = d['contexto'].get('claves_heredadas', [])
        if not isinstance(old, list) or any(k not in RETIRADAS for k in old):
            raise ErrorFormulario('detectado.json: claves heredadas inválidas')

    def esquematizar(self, obj, prefix=''):
        for key, v in obj.items():
            path = (prefix+'.' if prefix else '')+key
            if path in self.modulo.FREE_NAME_MAPS:
                names = list(v)
                for k in self.deteccion['claves']:
                    if k.startswith(path+'.') and k[len(path)+1:].split('.')[0] not in names:
                        names.append(k[len(path)+1:].split('.')[0])
                sample = next(iter(v.values()), '' if path == 'conexiones' else {})
                self.mapas[path] = {'nombres': names, 'muestra': sample}
                self.orden.append(path)
                if isinstance(sample, dict):
                    self.esquematizar(sample, path+'.{nombre}')
                else:
                    self.esquema[path+'.{nombre}'] = sample
                    self.orden.append(path+'.{nombre}')
            elif isinstance(v, dict):
                self.esquematizar(v, path)
            else:
                self.esquema[path] = v
                self.orden.append(path)
        if not prefix and self.stack in ('springboot', 'nextjs'):
            a, g = self.politica['BF01']['orden']
            self.orden.remove(a)
            self.orden.insert(self.orden.index(g), a)

    def condicion_clave(self, path):
        terms = []
        for rule in self.meta['reglas']:
            key, expr = rule.split(' :: ', 1)
            if path == key or path.startswith(key+'.'):
                terms += [term(k, v, op) for k, op, v in self.llamar('terminos_condicion', expr, self.meta, {})]
        if path.startswith('devops.') and path != 'devops.infraestructura':
            terms.append(term('devops.infraestructura', 'jenkins-kubernetes'))
        return unir(cond(*terms))

    def leer_fichas(self):
        docs, glosario, text = {}, [], []
        actual, grupo, etiqueta = None, None, None
        rama, inicio, fence = cond(), 1, False
        def flush():
            nonlocal text, etiqueta
            if text:
                bloque = {'id': f'{actual or "glosario"}:{inicio}', 'clase': 'markdown', 'texto': '\n'.join(text),
                    'etiqueta': etiqueta, 'visibleSi': copy.deepcopy(rama), 'origen': {'archivo': 'config/claves.md', 'linea': inicio}}
                (glosario if actual is None else docs[actual]['bloques']).append(bloque)
                text, etiqueta = [], None
        for n, line in enumerate((self.sources/'config/claves.md').read_text(encoding='utf-8').splitlines(), 1):
            abre = re.fullmatch(r'<!-- si ([\w.-]+)=([\w|.-]+) -->', line)
            if abre and not fence:
                flush()
                key, raw = abre.groups()
                if grupo is not None and grupo != key:
                    raise ErrorFormulario(f'claves.md:{n}: bloque anidado')
                values = []
                for v in raw.split('|'):
                    matches = [x for x in self.opciones.get(key, []) if self.llamar('formato_escalar', x) == v]
                    if len(matches) != 1:
                        raise ErrorFormulario(f'claves.md:{n}: marca inválida')
                    values.append(matches[0])
                rama, grupo = cond({'clave': key, 'op': '=', 'valores': values}), key
                continue
            if line == '<!-- fin -->' and not fence:
                flush()
                if grupo is None:
                    raise ErrorFormulario(f'claves.md:{n}: fin sin si')
                rama, grupo = cond(), None
                continue
            heading = re.fullmatch(r'## ([\w.{}-]+)', line)
            if heading and not fence:
                flush()
                actual = heading[1]
                if actual in docs:
                    raise ErrorFormulario('ficha duplicada')
                docs[actual] = {'linea': n, 'bloques': [], 'envoltura': copy.deepcopy(rama)}
                continue
            label = re.match(r'^\*\*(.+?):\*\*', line)
            if not fence and (not line.strip() or label):
                flush()
            if line.strip() or fence:
                if not text:
                    inicio = n
                if label and not fence:
                    etiqueta = label[1]
                text.append(line)
            if line.startswith('```'):
                fence = not fence
        flush()
        if grupo is not None or fence:
            raise ErrorFormulario('claves.md: bloque sin cierre')
        return docs, glosario

    def dominio(self, key, v):
        if key in self.opciones:
            return self.opciones[key]
        if type(v) is bool:
            return [True, False]
        return {'frontend.gestor_paquetes': ['npm', 'pnpm', 'yarn'],
            'devops.entornos.{nombre}.imagen': ['construir', 'promover'],
            **({k: ['PascalCase', 'snake_case', 'camelCase'] for k in ('nomenclatura.tablas', 'nomenclatura.columnas')} if self.stack == 'mysql' else {})}.get(key)

    @staticmethod
    def literal(v):
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)

    def ficha(self, key, sample, mapa=None):
        if key not in self.docs:
            raise ErrorFormulario('falta ficha de '+key)
        doc, options = self.docs[key], None
        domain = None if mapa else self.dominio(key, sample)
        if domain is not None:
            options = []
            for v in domain:
                propios, ejemplos = [], []
                for b in doc['bloques']:
                    label = b['etiqueta'] or ''
                    lit = re.search(r'`([^`]+)`', label)
                    if lit and igual(self.llamar('escalar', lit[1]), v):
                        if label.startswith('Si eliges'):
                            propios.append(b['id'])
                        elif label.startswith('Si conservas'):
                            ejemplos.append(b['id'])
                options.append({'valor': v, 'titulo': 'Si eliges `'+self.literal(v)+'`', 'bloques': propios or ejemplos,
                    'ejemplo': not propios and bool(ejemplos), 'detectado': None, 'mostrarSi': cond(),
                    'aviso': SIN_PARRAFO if not (propios or ejemplos) else None})
        tipo = 'mapa' if mapa else 'booleano' if type(sample) is bool else 'entero' if type(sample) is int else 'texto_o_lista' if key == 'nomenclatura.prefijo_trigger' else 'lista_textos' if isinstance(sample, list) else 'texto'
        campo = key.split('.')[-1]
        group = next((g for g, campos in self.politica.get('B02', {}).get('grupos', {}).items() if campo in campos), None) if key.startswith('devops.entornos.{nombre}.') else None
        fijas = []
        if key == 'integraciones.gestion_usuarios' and self.stack != 'mysql':
            fijas.append({'cuando': cond(term('integraciones.autenticacion', 'ninguna')), 'valor': 'ninguna', 'causa': 'Sin autenticación no hay gestión de usuarios.'})
        for (left, value), req in self.requisitos:
            for target, expected in req:
                if target == key:
                    fijas.append({'cuando': cond(term(left, value)), 'valor': expected, 'causa': 'Una opción elegida requiere este valor.'})
        if key == 'devops.entornos.{nombre}.desplegar':
            fijas.append({'cuando': cond(term('devops.entornos.{nombre}.imagen', 'promover')), 'valor': True, 'causa': 'Promover requiere activar el despliegue.'})
        return {'clave': mapa or key, 'origenFicha': {'archivo': 'config/claves.md', 'linea': doc['linea']},
            'tipo': tipo, 'admiteNull': key in NULABLES, 'opciones': options, 'bloques': copy.deepcopy(doc['bloques']),
            'visibleSi': unir(self.condicion_clave(mapa or key), doc['envoltura']),
            'deteccion': self.deteccion['claves'].get(key),
            'propuesta': {'valor': sample, 'claseOrigen': 'valor por defecto', 'causa': 'Plantilla; requiere elección expresa'},
            'fijarSi': fijas, 'agrupacion': group}

    def efectivos(self, elecciones):
        data, fijas, conflictos = copy.deepcopy(elecciones), {}, {}
        def fijar(key, v, causa):
            actual = obtener(data, key)
            if actual is AUSENTE:
                poner(data, key, v)
            elif not igual(actual, v):
                conflictos.setdefault(key, causa)
            fijas[key] = causa
        for key, v in self.constantes.items():
            fijar(key, v, self.causas_constantes[key])
        for _ in range(len(self.opciones)+4):
            antes = copy.deepcopy(data)
            regla_gestion = self.politica.get('BF02')
            if regla_gestion and cumple(regla_gestion['cuando'], data):
                fijar(regla_gestion['clave'], regla_gestion['valor'], 'BF02: sin autenticación no hay gestión de usuarios')
            for (key, v), req in self.requisitos:
                if igual(obtener(data, key), v):
                    for target, expected in req:
                        fijar(target, expected, 'C05: '+key+' exige '+target+'='+self.literal(expected))
            for key, domain in self.opciones.items():
                if obtener(data, key) is AUSENTE:
                    remaining = [v for v in domain if not any(k == key and igual(x, v) and any(
                        obtener(data, t) is not AUSENTE and not igual(obtener(data, t), e) for t, e in req)
                        for (k, x), req in self.requisitos)]
                    if len(remaining) == 1:
                        fijar(key, remaining[0], 'C05: único valor compatible con las opciones ya elegidas')
            envs = obtener(data, 'devops.entornos', {})
            if self.stack == 'springboot' and obtener(data, 'devops.infraestructura') == 'jenkins-kubernetes' and isinstance(envs, dict):
                for name, e in envs.items():
                    if not isinstance(e, dict):
                        continue
                    base = 'devops.entornos.'+name
                    if 'imagen' not in e:
                        otro_constructor = any(n != name and isinstance(x, dict) and x.get('imagen') == 'construir' for n, x in envs.items())
                        restantes = [x for x in ('construir', 'promover') if not (x == 'construir' and otro_constructor) and not (x == 'promover' and e.get('desplegar') is False)]
                        if len(restantes) == 1:
                            fijar(base+'.imagen', restantes[0], 'B14/C05: única acción compatible con el resto de los entornos y la elección de despliegue')
                    if e.get('imagen') == 'promover':
                        fijar(base+'.desplegar', True, 'B14: promover requiere activar el despliegue')
            if data == antes:
                break
        return data, fijas, conflictos

    def rutas(self, data, potenciales=False):
        expandir = copy.deepcopy(data)
        if potenciales:
            for k, m in self.mapas.items():
                poner(expandir, k, {name: {} for name in m['nombres']})
        for key in self.orden:
            if key in self.campos:
                yield from self.llamar('rutas_concretas', expandir, key)

    def activo(self, ruta, data):
        normal = self.normal(ruta)
        f = self.campos.get(normal)
        nombre = next((p for p, n in zip(ruta.split('.'), normal.split('.')) if n == '{nombre}'), None)
        return bool(f and self.llamar('condicion_activa', self.meta, ruta, data) and cumple(f['visibleSi'], data, nombre, self.llamar))

    def visibles(self, elecciones):
        data, fijas, _ = self.efectivos(elecciones)
        keys, bloques = [], []
        for ruta in self.rutas(data):
            if not self.activo(ruta, data):
                continue
            normal = self.normal(ruta)
            nombre = next((p for p, n in zip(ruta.split('.'), normal.split('.')) if n == '{nombre}'), None)
            if ruta in fijas:
                bloques.append('fijada:'+ruta)
            else:
                keys.append(ruta)
            for b in self.campos[normal]['bloques']:
                if cumple(b['visibleSi'], data, nombre, self.llamar):
                    bloques.append(b['id'].replace('{nombre}', nombre or '{nombre}'))
        return {'claves': keys, 'fragmentos': bloques}

    def datos_html(self, fingerprint):
        secciones, mapas = [], []
        for section in self.modelo:
            fs = [self.campos[k] for k in self.orden if k in self.campos and k.split('.')[0] == section and '{nombre}' not in k]
            if fs:
                secciones.append({'ruta': section, 'titulo': section.replace('_', ' ').capitalize(), 'fichas': fs})
        for key, m in self.mapas.items():
            mapas.append({'ruta': key, 'libre': True, 'tipoEntrada': 'mapa' if isinstance(m['muestra'], dict) else 'texto',
                'campos': [f for k, f in self.campos.items() if k.startswith(key+'.{nombre}')],
                'entradasPropuestas': [{'nombre': name, 'origen': 'plantilla/detección',
                    'camposDetectados': {k: v for k, v in self.deteccion['claves'].items() if k == key+'.'+name or k.startswith(key+'.'+name+'.')},
                    'valoresPlantilla': obtener(self.modelo, key+'.'+name, {})} for name in m['nombres']],
                'visibleSi': self.campos[key]['visibleSi']})
        return {'version': 1, 'stack': self.stack, 'huella': fingerprint, 'contexto': self.deteccion['contexto'],
            'glosario': self.glosario, 'secciones': secciones, 'mapas': mapas,
            'avisos': [{'id': r['id'], 'texto': r['texto_usuario'], 'cuando': r.get('cuando_usuario', cond()),
                'origenRegla': r['id']} for r in REGLAS_GUIA[self.stack] if 'texto_usuario' in r]}


def formato(cat, key, value):
    f = cat.campos[key]
    if value is None:
        return None if f['admiteNull'] else 'no admite null'
    tipo = f['tipo']
    valido = (isinstance(value, dict) if tipo == 'mapa' else type(value) is bool if tipo == 'booleano'
        else type(value) is int if tipo == 'entero' else isinstance(value, list) and all(isinstance(x, str) for x in value) if tipo == 'lista_textos'
        else isinstance(value, str) or isinstance(value, list) and bool(value) and all(isinstance(x, str) for x in value) if tipo == 'texto_o_lista'
        else isinstance(value, str))
    if not valido:
        return 'formato inválido: se esperaba '+tipo
    if f['opciones'] is not None and not any(igual(value, o['valor']) for o in f['opciones']):
        return 'fuera de opciones permitidas'
    if isinstance(value, str) and not value.strip():
        return 'texto vacío'
    if key == 'documentacion.url_api' and not url_valida(value):
        return 'API HTTP(S) sin credenciales ni parámetros requerida'
    if key == 'documentacion.timeout_chat' and not 1 <= value <= 3600:
        return 'debe ser un entero entre 1 y 3600'
    if key == 'documentacion.variable_password' and not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', value):
        return 'solo nombre de variable'
    if key == 'backend.java' and value < 1:
        return 'Java debe ser una versión mayor positiva'
    if key in ('backend.spring_boot', 'frontend.version', 'base_de_datos.version') and (not re.fullmatch(r'[0-9][A-Za-z0-9.+_-]*', value)):
        return 'debe ser una versión literal sin rangos'
    if key == 'backend.group':
        reservadas = set('abstract assert boolean break byte case catch char class const continue default do double else enum extends final finally float for goto if implements import instanceof int interface long native new package private protected public return short static strictfp super switch synchronized this throw throws transient try void volatile while true false null _'.split())
        if not all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', p) and p not in reservadas for p in value.split('.')):
            return 'debe ser un paquete Java sin guiones ni palabras reservadas'
    if key in ('backend.perfil_local', 'devops.entornos.{nombre}.sufijo') and not re.fullmatch(r'[a-z][a-z0-9]*', value):
        return 'debe ser un identificador en minúsculas'
    if key in ('backend.jdk_ruta_desarrollo', 'devops.java_home_nodo', 'devops.java_home_contenedor') and (not value.startswith('/') or any(x in value for x in (',', '\r', '\n', '\0'))):
        return 'debe ser una sola ruta POSIX absoluta, sin comas'
    if key == 'devops.jdk_url' and not url_valida(value):
        return 'se esperaba URL HTTP(S) sin credenciales'
    if key == 'devops.jenkinsfile' and (value.startswith('/') or '..' in value or '\\' in value or re.match(r'[A-Za-z]+:', value) or any(p == 'account' or p.startswith('.env') or not p for p in value.split('/')) or re.search(r'[\r\n\0]', value)):
        return 'ruta relativa de pipeline inválida'
    if key.startswith('devops.nodos.') and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', value):
        return 'etiqueta de nodo inválida'
    if key in ('devops.credencial_bd_pruebas', 'devops.entornos.{nombre}.credencial_kubeconfig') and not re.fullmatch(r'[A-Za-z0-9_.-]+', value):
        return 'solo ID de credencial Jenkins'
    if key == 'integraciones.variables_autenticacion' and (not value or any(not re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}', x) for x in value)):
        return 'solo lista no vacía de NOMBRES de variables'
    if key.startswith('nomenclatura.'):
        name = key.split('.')[-1]
        comodin = '{AliasPascal}' if name == 'clase_aplicacion' else '{nombre}' if name == 'archivo_seccion_ui' else '{Entidad}'
        if name in ('clase_aplicacion', 'archivo_seccion_ui', 'clave_primaria', 'controlador_interfaz', 'controlador_implementacion', 'servicio_interfaz', 'servicio_implementacion', 'repositorio_interfaz', 'repositorio_implementacion', 'modelo', 'request', 'response') and comodin not in value:
            return 'debe conservar el comodín '+comodin
        if name.startswith('prefijo_') and any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', x) for x in (value if isinstance(value, list) else [value])):
            return 'prefijo de identificador inválido'
    if key.startswith('devops.entornos.{nombre}.'):
        name = key.split('.')[-1]
        if name == 'rama' and (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]*(?:/\*)?', value) or '..' in value or '//' in value or value.endswith('/') or any(p.startswith('.') or p.endswith(('.', '.lock')) for p in value.removesuffix('/*').split('/'))):
            return 'rama exacta o prefijo xxx/* inválido'
        if name == 'replicas' and value < 1:
            return 'réplicas debe ser entero positivo'
        if name.startswith('cpu_') and not re.fullmatch(r'[1-9][0-9]*m', value):
            return 'CPU positiva con unidad m requerida'
        if name.startswith('memoria_') and not re.fullmatch(r'[1-9][0-9]*(Ki|Mi|Gi|Ti)', value):
            return 'memoria positiva con unidad Ki/Mi/Gi/Ti requerida'
        if name in ('nodo_puerto_base', 'gateway_nodo_puerto') and not 30000 <= value <= 32767:
            return 'nodePort fuera de 30000–32767'
        if name == 'cors_origenes' and (not value or not all(url_valida(x, origen=True, sin_barra=True) for x in value)):
            return 'lista CORS no vacía de orígenes HTTP(S) sin ruta ni barra final requerida'
        if name == 'clerk_issuer_uri' and not url_valida(value, https=True, sin_barra=True):
            return 'issuer HTTPS sin barra final requerido'
    return None


def validar(cat, elecciones, vacias=False):
    data, fijas, conflictos = cat.efectivos(elecciones)
    pendientes, quitadas = {}, []
    def error(key, prioridad, msg):
        if key not in pendientes or prioridad < pendientes[key][0]:
            pendientes[key] = (prioridad, msg)
    def recorrer(obj, prefix=''):
        for k, v in obj.items():
            path = (prefix+'.' if prefix else '')+k
            normal = cat.normal(path)
            if not re.fullmatch(r'[\w-]+', k):
                error(prefix or 'valores', 0, 'nombre de clave o entrada inválido')
                continue
            if path in cat.constantes or path in RETIRADAS:
                error(path, 0, 'clave excluida de respuestas')
            elif normal in cat.campos:
                if parece_secreto(v):
                    error(path, 1, 'parece un valor secreto; indica solo el nombre')
                if normal in cat.mapas and isinstance(v, dict):
                    for name in v:
                        if not re.fullmatch(r'[A-Za-z0-9_-]+', name) or (normal == 'devops.entornos' and not re.fullmatch(r'[a-z][a-z0-9]{0,62}', name)):
                            error(path, 2, 'nombre de entrada de mapa inválido')
                    recorrer(v, path)
            elif any(x.startswith(normal+'.') for x in cat.campos) and isinstance(v, dict):
                recorrer(v, path)
            elif any(x.startswith(normal+'.') for x in cat.campos):
                error(path, 2, 'se esperaba un mapa')
            else:
                error(path, 0, 'clave desconocida')
    recorrer(elecciones)
    rutas = list(cat.rutas(data, potenciales=vacias))
    for path in rutas:
        normal = cat.normal(path)
        f = cat.campos[normal]
        v = obtener(data, path)
        if not vacias and not cat.activo(path, data):
            if not any(path.startswith(p+'.') for p in quitadas):
                quitadas.append(path)
            continue
        if vacias:
            error(path, 4, 'obligatoria sin respuesta'+cat.llamar('explicar_condicion', cat.meta, path))
            continue
        if v is not AUSENTE:
            msg = formato(cat, normal, v)
            if msg:
                error(path, 2, msg)
            if normal == 'devops.entornos' and isinstance(v, dict) and not v:
                error(path, 2, 'se requiere al menos un entorno con acciones')
        elif path not in fijas:
            detected = cat.deteccion['claves'].get(path)
            if detected:
                error(path, 3, 'detectada sin elegir ('+detected['origen']+')')
            elif f['visibleSi']['todos']:
                error(path, 5, 'condicional activa sin respuesta'+cat.llamar('explicar_condicion', cat.meta, path))
            else:
                error(path, 4, 'obligatoria vacía')
    for key, causa in conflictos.items():
        error(key, 6, 'combinación inválida: '+causa)
    envs = obtener(data, 'devops.entornos', {})
    if cat.stack == 'springboot' and obtener(data, 'devops.infraestructura') == 'jenkins-kubernetes' and isinstance(envs, dict):
        builders = [n for n, e in envs.items() if isinstance(e, dict) and e.get('imagen') == 'construir']
        if len(builders) > cat.politica['B14']['max_construir']:
            for n in builders:
                error('devops.entornos.'+n+'.imagen', 6, 'como máximo un entorno puede construir')
        ramas, sufijos, gateways = [], {}, {}
        for name, e in envs.items():
            if not isinstance(e, dict):
                error('devops.entornos.'+name, 2, 'debe ser un mapa de campos')
                continue
            base = 'devops.entornos.'+name
            rama, sufijo = e.get('rama'), e.get('sufijo')
            if isinstance(rama, str):
                pre = rama[:-1] if rama.endswith('/*') else None
                for r, p, otro in ramas:
                    if rama == r or (p and (pre.startswith(p) or p.startswith(pre) if pre else rama.startswith(p))) or (pre and not p and r.startswith(pre)):
                        error(base+'.rama', 6, 'rama solapada con '+otro)
                ramas.append((rama, pre, name))
            if isinstance(sufijo, str):
                if sufijo in sufijos or sufijo == obtener(data, 'backend.perfil_local'):
                    error(base+'.sufijo', 6, 'sufijo repetido o igual al perfil local')
                sufijos[sufijo] = name
            if e.get('desplegar') is True:
                port = e.get('gateway_nodo_puerto')
                if type(port) is int and obtener(data, 'backend.gateway') is not None:
                    if port in gateways:
                        error(base+'.gateway_nodo_puerto', 6, 'puerto gateway repetido')
                    gateways[port] = name
                def cantidad(v):
                    m = re.fullmatch(r'([1-9][0-9]*)(m|Ki|Mi|Gi|Ti)', v) if isinstance(v, str) else None
                    return int(m[1]) * ({'m': 1, 'Ki': 1024, 'Mi': 1024**2, 'Gi': 1024**3, 'Ti': 1024**4}[m[2]]) if m else None
                for recurso in ('cpu', 'memoria'):
                    a, b = cantidad(e.get(recurso+'_peticion')), cantidad(e.get(recurso+'_limite'))
                    if a is not None and b is not None and a > b:
                        error(base+'.'+recurso+'_peticion', 6, 'petición mayor que límite')
    for key, m in cat.mapas.items():
        actual = obtener(data, key, {})
        if not cat.activo(key, data):
            if key not in quitadas:
                quitadas.append(key)
            continue
        if isinstance(actual, dict):
            quitadas += [key+'.'+n for n in m['nombres'] if n not in actual]
    quitadas += cat.deteccion['contexto'].get('claves_heredadas', [])
    quitadas = [p for p in dict.fromkeys(quitadas) if not any(p != q and p.startswith(q+'.') for q in quitadas)]
    if pendientes:
        orden = {p: i for i, p in enumerate(rutas)}
        return 1, ['PENDIENTE '+key+': '+pendientes[key][1] for key in sorted(pendientes, key=lambda p: (orden.get(p, -1), p))]
    valores = dict(cat.constantes)
    for path in cat.rutas(data):
        v = obtener(data, path)
        if v is not AUSENTE and cat.activo(path, data) and (not isinstance(v, dict) or not v):
            valores[path] = v
    return 0, {'valores': valores, 'quitadas': quitadas, 'fijadas': {k: v for k, v in fijas.items() if k in valores}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='orden', required=True)
    for name in ('generar', 'validar', 'visibles'):
        p = sub.add_parser(name)
        p.add_argument('--sources', required=True, type=Path)
        if name != 'visibles':
            p.add_argument('--detectado', required=True, type=Path)
        if name == 'generar':
            p.add_argument('--salida', required=True, type=Path)
        else:
            p.add_argument('--respuestas', required=True, type=Path)
    try:
        args = parser.parse_args(argv)
        respuestas = leer_json(args.respuestas) if args.orden != 'generar' else None
        if respuestas is not None and not isinstance(respuestas, dict):
            raise ErrorFormulario('respuestas.json debe ser un objeto')
        # Una huella distinta tiene prioridad incluso si el catálogo cambió de formato.
        # Se comparan los bytes antes de interpretar detección y respuestas.
        if args.orden == 'validar' and respuestas:
            checker = importar(KIT/'checkers/check-formulario.py', 'huella_formulario')
            esperada = huella(args.sources.resolve(), args.detectado,
                checker.huella_fuentes(KIT/'herramientas/formulario-app'))
            if respuestas.get('huella') != esperada:
                print('PENDIENTE huella: el formulario no corresponde al catálogo o la detección actuales')
                return 1
        cat = Catalogo(args.sources, leer_json(args.detectado) if args.orden != 'visibles' else None)
        if args.orden == 'visibles':
            data = respuestas.get('valores', {}) if respuestas else {}
            if not isinstance(data, dict):
                raise ErrorFormulario('valores debe ser un objeto')
            print(json.dumps(cat.visibles(data), ensure_ascii=False))
            return 0
        if args.orden == 'validar' and respuestas == {}:
            codigo, resultado = validar(cat, {}, vacias=True)
            print('\n'.join(resultado))
            _, app_vacio = compilado()
            print('SOBRE esperado: ' + json.dumps({'version': 1, 'huella': huella(cat.sources, args.detectado, app_vacio), 'valores': {}}))
            return codigo
        html, app = compilado()
        fingerprint = huella(cat.sources, args.detectado, app)
        if args.orden == 'generar':
            salida = args.salida.resolve()
            if salida.is_relative_to(cat.sources) or salida.is_relative_to((KIT/'sources').resolve()) or salida == (KIT/'herramientas/formulario.html').resolve():
                raise ErrorFormulario('la salida debe estar fuera de sources y del formulario compilado')
            raw = json.dumps(cat.datos_html(fingerprint), ensure_ascii=False, allow_nan=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
            patron = re.compile(r'(<script\b(?=[^>]*\bid=["\x27]datos["\x27])[^>]*>).*?(</script\s*>)', re.S|re.I)
            nuevo, n = patron.subn(lambda m: m[1]+raw+m[2], html)
            if n != 1:
                raise ErrorFormulario('no se encontró un único hueco de datos')
            salida.write_text(nuevo, encoding='utf-8')
            print(str(salida))
            return 0
        if respuestas and respuestas.get('huella') != fingerprint:
            print('PENDIENTE huella: el formulario no corresponde al catálogo o la detección actuales')
            return 1
        if respuestas and (set(respuestas) != {'version', 'huella', 'valores'} or type(respuestas['version']) is not int or respuestas['version'] != 1 or not isinstance(respuestas['valores'], dict)):
            raise ErrorFormulario('sobre de respuestas inválido: version, huella y valores requeridos')
        codigo, resultado = validar(cat, respuestas.get('valores', {}), vacias=not respuestas)
        print('\n'.join(resultado) if codigo else json.dumps(resultado, ensure_ascii=False, allow_nan=False))
        return codigo
    except (ErrorFormulario, OSError, UnicodeError, TypeError, KeyError, ValueError, RecursionError) as e:
        mensaje = str(e) if isinstance(e, ErrorFormulario) else 'entrada ilegible o estructura inválida'
        print('ERROR formulario: '+mensaje, file=sys.stderr)
        return 2


# Mantener junto con «Paso 4 — Decidir con el formulario» de la guía.
# Cada entrada cita el texto vigente del paso 4; test/referencias-guia.py comprueba rango y cita.
COMUNES = [{'id': 'C01',
  'lineas_guia': '289–291',
  'cita_guia': '`version_esquema`, `proyecto.stack`, `backend.build`',
  'claves': ['proyecto.stack', 'documentacion.modelo_*'],
  'texto': 'Excluir de respuestas `version_esquema`, `proyecto.stack` y los tres `documentacion.modelo_*`; '
           'conservar versión/stack de la plantilla y fijar modelos en `null`.'},
 {'id': 'C02',
  'lineas_guia': '287–288',
  'cita_guia': 'El formulario muestra el glosario antes de las decisiones',
  'claves': ['stack.yaml'],
  'texto': 'Orden de secciones/campos: el de `stack.yaml`; ninguna propuesta cuenta como elección. Etiquetas '
           'de origen: `detectado`, `valor por defecto`, `hay que decidirlo`.'},
 {'id': 'C03',
  'lineas_guia': '300–303',
  'cita_guia': 'El formulario distingue «detectado»',
  'claves': [],
  'texto': 'Sin detección, las variables propias del proyecto son «hay que decidirlo»; el ejemplo de ficha y '
           'el valor por defecto se identifican por separado. Recomendación nunca equivale a una respuesta.'},
 {'id': 'C04',
  'lineas_guia': '362–365',
  'cita_guia': 'Las únicas agrupaciones son rama/imagen/desplegar',
  'claves': [],
  'texto': 'Una clave por decisión; las agrupaciones adicionales se añaden solo en BACK. No volver a '
           'preguntar claves contestadas.'},
 {'id': 'C05',
  'lineas_guia': '293–296',
  'cita_guia': 'Las fijadas por una respuesta o requisito',
  'claves': [],
  'texto': 'Fijar solo si las decisiones o restricciones dejan un único valor válido; mostrar causa. Una '
           'coincidencia con detección/plantilla no fija. Excluir condicionales inactivas y explicar cómo '
           'reactivarlas.'},
 {'id': 'C06',
  'lineas_guia': '399–400',
  'cita_guia': 'de variables, nunca sus valores. Con gestión organizaciones',
  'claves': ['documentacion.variable_password'],
  'texto': 'Textos libres de variables: solo nombres; aplicar el detector de secretos, sin almacenar '
           'valores sospechosos. `documentacion.variable_password`: nombre de variable o `null`.'},
 {'id': 'C07',
  'lineas_guia': '336–337',
  'cita_guia': 'Open Notebook es obligatorio para las tareas',
  'claves': ['documentacion.url_api'],
  'texto': '`documentacion.url_api`: HTTP(S), obligatoria y no nula; `variable_password`: texto de nombre o '
           '`null`; `timeout_chat`: entero 1–3600. Aviso Open Notebook obligatorio, sin preguntar si '
           'funciona; modelos configurables más adelante, hoy `null`.'},
 {'id': 'C08',
  'lineas_guia': '501–502',
  'cita_guia': 'heredadas herramientas.documentacion y, en back',
  'claves': ['herramientas.documentacion'],
  'texto': 'Retirar `herramientas.documentacion` si está en el punto de partida; nunca aceptarla en '
           'respuestas.'},
 {'id': 'C09',
  'lineas_guia': '499–500',
  'cita_guia': 'orden y comentarios: las listas van como',
  'claves': [],
  'texto': 'Listas como JSON tipado; al trasladar al YAML usar `[valor1, valor2]` y conservar comentarios.'},
 {'id': 'C10',
  'lineas_guia': '327–328',
  'cita_guia': 'Nomenclatura conserva los comodines',
  'claves': ['nomenclatura.*'],
  'texto': '`nomenclatura.*`: proponer detección o recomendado del comentario, conservar comodines y '
           'dominios del comentario.'},
 {'id': 'C11',
  'lineas_guia': '471–474',
  'cita_guia': '- Con codebase_memory true pregunta',
  'claves': ['herramientas.codebase_memory'],
  'texto': '`herramientas.codebase_memory`: booleano; `true` requiere confirmación posterior de CLI '
           'instalada. Aviso índice local por clon/worktree; sin CLI ofrecer `false` o el comando literal de '
           'instalación de la guía, sin ejecutarlo.'},
 {'id': 'C12',
  'lineas_guia': '451–452',
  'cita_guia': '- Si una respuesta libre distinta de proyecto.nombre',
  'claves': ['proyecto.nombre'],
  'texto': 'Comprobación posterior si una respuesta libre distinta de `proyecto.nombre` coincide con el '
           'nombre del proyecto o carpeta; no aceptarla como dato real sin confirmación. No citar sesiones '
           'anteriores ni claves inexistentes.'},
 {'id': 'C13',
  'lineas_guia': '427–428',
  'cita_guia': 'Con null, ninguna, false o lista vacía permitidos explica',
  'claves': [],
  'texto': 'Si una elección vacía es válida (`null`, `ninguna`, `false`, `[]`), conservar «Cambiarla '
           'después»; no crear `null` para satisfacer una obligatoria.'},
 {'id': 'C14',
  'lineas_guia': '319–323',
  'cita_guia': 'Las versiones son aquellas con las que el usuario trabajará',
  'claves': [],
  'texto': 'Las versiones son el destino de trabajo. Con código recomendar detección y avisar '
           '`change-version` si cambia; sin código explicar creación futura.'}]

BACK_FRONT = [{'id': 'BF01',
  'lineas_guia': '288–290',
  'cita_guia': '`stack.yaml`; en back y front, autenticación va antes',
  'claves': [],
  'texto': 'Dentro de `integraciones`, mover `autenticacion` antes de `gestion_usuarios`, sin reordenar '
           'otras claves.'},
 {'id': 'BF02',
  'lineas_guia': '296',
  'cita_guia': 'En back y front, con autenticación ninguna',
  'claves': ['requisitos.yaml'],
  'texto': 'Con `autenticacion=ninguna`, fijar `gestion_usuarios=ninguna`, causa «sin autenticación no hay '
           'gestión de usuarios». Las implicaciones de `requisitos.yaml` corroboran esta reducción.'},
 {'id': 'BF03',
  'lineas_guia': '330–332',
  'cita_guia': 'Gestión de usuarios distingue ninguna (sin módulo)',
  'claves': [],
  'texto': 'Explicar modelos de gestión: ninguna / organizaciones de Clerk / invitación a aplicación. Con '
           'módulo existente recomendar modelo detectado; sin módulo recomendar `ninguna`. Con gestión '
           'activa avisar registro por invitación, ausencia de roles y orden base → back → front.'},
 {'id': 'BF04',
  'lineas_guia': '429–430',
  'cita_guia': 'después cambiando stack, regenerando y usando respectivamente add-user-management',
  'claves': [],
  'texto': 'Aviso al elegir gestión `ninguna`: se puede activar después cambiando stack, regenerando y '
           'usando `add-user-management` en orden base → back → front.'},
 {'id': 'BF05',
  'lineas_guia': '430',
  'cita_guia': 'back → front) y add-authentication; este último',
  'claves': [],
  'texto': 'Aviso al elegir autenticación `ninguna`: activar Clerk después mediante regeneración y '
           '`add-authentication`; la seguridad ya existente del gateway solo se informa.'},
 {'id': 'BF06',
  'lineas_guia': '302–303',
  'cita_guia': 'usuario. Conserva las fichas completas, sus ejemplos, el cuerpo de error',
  'claves': ['api_error.campo_codigo'],
  'texto': '`api_error.campo_codigo`: texto o `null`; mostrar ejemplo con/sin código antes de decidir; '
           'recomendar `null` salvo contrato publicado. Sin manejador, la respuesta define el contrato.'},
 {'id': 'BF07',
  'lineas_guia': '475–482',
  'cita_guia': '- En back y front informa Java ≥21',
  'claves': [],
  'texto': 'Interacción posterior SonarQube: Java ≥21 del PATH; permiso del instalador para 7.6, licencia, '
           'descarga/ubicación, solo presencia de variables, alternativa de JAR propio y bloqueo si no '
           'autoriza. No pedir MCP/URL para stack.'}]

BACK = [{'id': 'B01',
  'lineas_guia': '501–502',
  'cita_guia': 'heredadas herramientas.documentacion y, en back',
  'claves': ['sonarqube.project_key_patron', 'devops.jdk_herramienta'],
  'texto': 'Excluir/fijar `backend.build=gradle`; eliminar heredadas `sonarqube.project_key_patron`, '
           '`devops.jdk_herramienta`, sin aceptarlas en respuestas.'},
 {'id': 'B02',
  'lineas_guia': '362–364',
  'cita_guia': 'Las únicas agrupaciones son rama/imagen/desplegar',
  'claves': [],
  'texto': 'Agrupaciones visuales permitidas: por entorno `[rama, imagen, desplegar]`; compartir/separar '
           'credencial con IDs; `[replicas, cpu_peticion, cpu_limite, memoria_peticion, memoria_limite, '
           'nodo_puerto_base, gateway_nodo_puerto]` en cada entorno desplegable. CORS e issuer fuera de esas '
           'agrupaciones.'},
 {'id': 'B03',
  'lineas_guia': '396–400',
  'cita_guia': 'Para credenciales nuevas puedes ofrecer',
  'claves': [],
  'texto': 'Credencial nueva: ejemplos `jenkins-kubeconfig-file` compartida o '
           '`kubeconfig-dev`/`kubeconfig-main` separadas, aviso «créala en Jenkins con exactamente este ID», '
           'o libre. Existentes: libre con detección. Escribir solo IDs por entorno.'},
 {'id': 'B04',
  'lineas_guia': '363–365',
  'cita_guia': 'con sus IDs, y recursos/nodePorts por entorno desplegable',
  'claves': [],
  'texto': 'Recursos: presentar detección inequívoca con unidades/origen, o valores de plantilla sin '
           'detección, frente a personalización. Diferencias no se resuelven eligiendo un servicio o bloque. '
           'Avisar consumo conjunto si comparten clúster antes de recomendar.'},
 {'id': 'B05',
  'lineas_guia': '321–322',
  'cita_guia': 'sin código, son las de la creación futura. Java es la versión mayor.',
  'claves': ['backend.java'],
  'texto': '`backend.java`: entero mayor positivo, nunca versión de parche; rutas del desarrollador, nodo e '
           'imagen son distintas claves y deben corresponder a esa mayor.'},
 {'id': 'B06',
  'lineas_guia': '453–455',
  'cita_guia': '- Para JDK desarrollo usa la detección permitida',
  'claves': ['backend.jdk_ruta_desarrollo'],
  'texto': '`backend.jdk_ruta_desarrollo`: ruta POSIX absoluta única sin comas o `null`; proponer detección '
           'con origen, mostrar diferencias; la búsqueda de carpeta queda en el chat. `null` no gestiona la '
           'propiedad Gradle. Activa incluso sin DevOps.'},
 {'id': 'B07',
  'lineas_guia': '324–326',
  'cita_guia': '`backend.group` es el group y la raíz de paquetes Java',
  'claves': ['backend.group'],
  'texto': '`backend.group`: detección de Gradle o decidir con el usuario; letras, números, `_` y puntos, '
           'sin guiones; identificadores Java válidos. Sin servicios es el Group de Initializr.'},
 {'id': 'B08',
  'lineas_guia': '297–298',
  'cita_guia': 'Con infraestructura ninguna se quita toda',
  'claves': ['devops.*'],
  'texto': 'Con `infraestructura=ninguna`, quitar toda `devops.*` salvo `infraestructura`. Con Clerk '
           'desactivado quitar issuer global y por entorno y variables; variables y JPA también se rigen por '
           '`requerida_con`.'},
 {'id': 'B09',
  'lineas_guia': '399–400',
  'cita_guia': 'de variables, nunca sus valores. Con gestión organizaciones',
  'claves': [],
  'texto': '`variables_autenticacion` con gestión organizaciones: ofrecer añadir '
           '`CLERK_DEFAULT_INVITER_USER_ID`, opcional, como nombre.'},
 {'id': 'B10',
  'lineas_guia': '258',
  'cita_guia': '  Sin pipeline propone `devops/Jenkinsfile`',
  'claves': ['devops.jenkinsfile'],
  'texto': '`devops.jenkinsfile`: detección por nombres; sin archivo proponer `devops/Jenkinsfile`; con '
           'varios preguntar pipeline antes del formulario/detección dependiente. Avisar que cambiar la ruta '
           'no renombra ni actualiza Jenkins.'},
 {'id': 'B11',
  'lineas_guia': '462–466',
  'cita_guia': '  Recuerda las funciones de los nodos:',
  'claves': [],
  'texto': 'Pregunta previa no clave «¿todo en un nodo?»; sí: pedir una etiqueta y usarla en las tres '
           'claves, sin derivarla de datos no confirmados; no: tres decisiones libres. Avisos funciones de '
           'cada nodo, compilación de reserva y ≥3 ejecutores si coinciden; JAVA_HOME por ruta, sin JDK '
           'administrado en Jenkins.'},
 {'id': 'B12',
  'lineas_guia': '411–415',
  'cita_guia': 'Elige los nombres de entorno y sus campos en orden',
  'claves': ['devops.entornos'],
  'texto': 'Mapa `devops.entornos`: elegir nombres y entradas; plantillas development/main son ejemplos sin '
           'selección. Nombre es carpeta; ramas sin entrada siguen compilando/analizando; no mantener '
           'entrada sin acciones.'},
 {'id': 'B13',
  'lineas_guia': '410',
  'cita_guia': 'En entornos, la rama es exacta o un prefijo',
  'claves': [],
  'texto': '`rama`: exacta o prefijo `xxx/*`; prohibir solapamiento entre entornos.'},
 {'id': 'B14',
  'lineas_guia': '413–415',
  'cita_guia': 'Solo ofrece construir/promover y como máximo un constructor.',
  'claves': [],
  'texto': '`imagen`: dominio `construir`/`promover`; como máximo un constructor; `promover` exige/fija '
           '`desplegar=true`. Ocultar `construir` para otras entradas si ya hay un constructor elegido; no '
           'introducir `ninguna`.'},
 {'id': 'B15',
  'lineas_guia': '414–416',
  'cita_guia': 'desplegar true; informa la causa. Sin desplegar',
  'claves': [],
  'texto': 'Con `desplegar=false`, ocultar/quitar recursos, puertos, CORS e issuer del entorno. `sufijo` '
           'sigue siendo obligatorio, incluidos development y los que no despliegan.'},
 {'id': 'B16',
  'lineas_guia': '416–417',
  'cita_guia': 'Pregunta sufijo para todos, incluido development.',
  'claves': [],
  'texto': 'Gateway por entorno y CORS solo con `backend.gateway!=null`; issuer por entorno solo con Clerk, '
           'además de despliegue. Se usa `requerida_con`, no reglas independientes divergentes.'},
 {'id': 'B17',
  'lineas_guia': '419–425',
  'cita_guia': 'Para CORS/issuer de un entorno puedes ofrecer reutilizar',
  'claves': [],
  'texto': 'Reutilización explícita por entorno: preferir anterior confirmado; si no existe, global/local. '
           'Mostrar valores y clave origen, diferencia local/front desplegado y respuesta libre siempre. '
           'CORS: lista no vacía HTTP(S), sin ruta/barra final, sin localhost/loopback/IP privada. Issuer: '
           'HTTPS sin barra final, sin recomendación. Si no cumple, explicar y pedir libre; no convertir en '
           'prohibición general de CORS privado introducido expresamente.'},
 {'id': 'B18',
  'lineas_guia': '456–460',
  'cita_guia': '- Para JDK contenedor propone la carpeta deducible',
  'claves': [],
  'texto': 'JDK contenedor: proponer solo carpeta deducible del nombre del tar de `jdk_url` bajo `/opt/`, '
           'confirmar; si no es deducible preguntar sin descargar. Nodo: preguntar si compilación es esta '
           'máquina, búsqueda restringida o ruta remota con `bin/javac`, sin inventar.'},
 {'id': 'B19',
  'lineas_guia': '467–470',
  'cita_guia': '- Con credencial BD explica que es un ID Jenkins',
  'claves': [],
  'texto': '`credencial_bd_pruebas`: ID Jenkins «Username with password» o `null`; avisar Treat username as '
           'secret, nombres `DB_HOST_<P>`, `DB_PORT_<P>`, `DB_NAME_<P>`, mayúsculas del perfil, formato JDBC '
           'y base compartida. Sin ID no se inyectan esas variables.'},
 {'id': 'B20',
  'lineas_guia': '432–433',
  'cita_guia': 'roles. Infraestructura ninguna se activa después',
  'claves': [],
  'texto': 'Con infraestructura ninguna, aviso de activación posterior/regeneración y artefactos mediante '
           'workflow con plan aprobado. Convertir heredadas rama_despliegue/entorno en propuesta de mapa por '
           'chat; preguntar los demás entornos.'},
 {'id': 'B21',
  'lineas_guia': '402–408',
  'cita_guia': 'En DevOps conserva los literales y orígenes F/H/I/J.',
  'claves': [],
  'texto': 'Adaptación de detección F/H/I/J: credBd, Slack, JAVA_HOME, tar, entornos y resources hacia las '
           'claves explícitas de la guía. `carpeta` es contexto; ignorar ephemeral-storage; derivar base con '
           'offset de B; registry solo inequívoco; CORS e issuer no se detectan.'}]

FRONT = [{'id': 'F01',
  'lineas_guia': '289–290',
  'cita_guia': '`version_esquema`, `proyecto.stack`, `backend.build`',
  'claves': [],
  'texto': 'Excluir/fijar `frontend.framework=nextjs`.'},
 {'id': 'F02',
  'lineas_guia': '253–254',
  'cita_guia': '- Si hay varios locks, pregunta cuál vale.',
  'claves': ['frontend.gestor_paquetes'],
  'texto': '`frontend.gestor_paquetes`: npm/pnpm/yarn según comentario; con varios locks resolver en chat '
           'cuál vale y aplazar retirada del sobrante a tarea posterior aprobada.'},
 {'id': 'F03',
  'lineas_guia': '483–488',
  'cita_guia': '- En front confirma si quiere verificar la feature',
  'claves': ['herramientas.agent_browser'],
  'texto': '`herramientas.agent_browser`: booleano; comprobación posterior de intención y CLI/navegador '
           'preparados, `false` si no quiere/no tiene CLI. Sin instalaciones; avisos API de desarrollo, Test '
           'mode/correo, remisión al manual para usuario y bloqueo anti-bots.'}]

SQL = [{'id': 'S01',
  'lineas_guia': '289–290',
  'cita_guia': '`version_esquema`, `proyecto.stack`, `backend.build`',
  'claves': [],
  'texto': 'Excluir/fijar `base_de_datos.motor=mysql`.'},
 {'id': 'S02',
  'lineas_guia': '249–252',
  'cita_guia': '- En SQL, lista primero los nombres de notebooks',
  'claves': [],
  'texto': 'Antes de G: preguntar notebook de datos de prueba y alias; exclusión por nombres '
           'datos/seed/prueba, salvo permiso explícito; no abrir los excluidos.'},
 {'id': 'S03',
  'lineas_guia': '335',
  'cita_guia': 'expresamente. Los nombres MCP son los que él indica',
  'claves': ['mcp.base_de_datos'],
  'texto': '`mcp.base_de_datos`: nombre registrado que da el usuario, sin leer configuraciones de '
           'herramientas.'},
 {'id': 'S04',
  'lineas_guia': '334–335',
  'cita_guia': 'En SQL se propone `conexiones: {}`',
  'claves': [],
  'texto': '`conexiones`: proponer `{}`; no añadir ninguna sin elección expresa del usuario. Al escribir '
           'YAML, `{}` en la misma línea; eliminar solo entradas y conservar comentarios.'},
 {'id': 'S05',
  'lineas_guia': '330–332',
  'cita_guia': 'Gestión de usuarios distingue ninguna (sin módulo)',
  'claves': ['integraciones.gestion_usuarios'],
  'texto': '`gestion_usuarios`: los tres modelos, recomendación de conservar el existente o ninguna si no '
           'existe; avisos de Clerk e integración base → back → front. No aplicar BF02 ni exigir '
           '`integraciones.autenticacion`, que SQL no tiene.'}]

REGLAS_GUIA = {'springboot': COMUNES + BACK_FRONT + BACK,
    'nextjs': COMUNES + BACK_FRONT + FRONT, 'mysql': COMUNES + SQL}

# Datos operativos de las reglas: no son solo avisos de presentación.
def _datos_regla(grupo, identificador, **datos):
    next(r for r in grupo if r['id'] == identificador).update(datos)


_datos_regla(COMUNES, 'C01', conservar=['version_esquema', 'proyecto.stack'],
    fijar={f'documentacion.{k}': None for k in ('modelo_chat', 'modelo_contexto_grande', 'modelo_transformacion')})
_datos_regla(COMUNES, 'C08', retirar=['herramientas.documentacion'])
_datos_regla(COMUNES, 'C11', texto_usuario='El índice es local y se crea por clon o worktree. Si eliges usarlo necesitas la CLI codebase-memory-mcp instalada; la IA lo confirmará contigo.')
_datos_regla(BACK_FRONT, 'BF01', orden=['integraciones.autenticacion', 'integraciones.gestion_usuarios'])
_datos_regla(BACK_FRONT, 'BF02', cuando=cond(term('integraciones.autenticacion', 'ninguna')),
    clave='integraciones.gestion_usuarios', valor='ninguna')
_datos_regla(BACK, 'B01', conservar=['backend.build'], retirar=['sonarqube.project_key_patron', 'devops.jdk_herramienta'])
_datos_regla(BACK, 'B02', grupos={'acciones': ['rama', 'imagen', 'desplegar'],
    'credenciales': ['credencial_kubeconfig'],
    'recursos': ['replicas', 'cpu_peticion', 'cpu_limite', 'memoria_peticion', 'memoria_limite', 'nodo_puerto_base', 'gateway_nodo_puerto']})
_datos_regla(BACK, 'B14', mapa='devops.entornos', campo='imagen', construir='construir',
    promover='promover', max_construir=1, exige={'desplegar': True})
_datos_regla(FRONT, 'F01', conservar=['frontend.framework'])
_datos_regla(SQL, 'S01', conservar=['base_de_datos.motor'])
_datos_regla(BACK_FRONT, 'BF03', texto_usuario='Gestión de usuarios: `ninguna` no instala módulo; `organizaciones` usa las organizaciones de Clerk; `aplicacion` gestiona perfiles con invitación desde la aplicación. Con gestión activa, Clerk debe permitir registro solo por invitación, no hay roles (cualquier usuario con sesión administra) y el orden de instalación es base → back → front.')
_datos_regla(BACK_FRONT, 'BF04', texto_usuario='Sin gestión de usuarios puedes activarla más adelante: cambia `stack.yaml`, regenera y usa `add-user-management` en orden base → back → front.', cuando_usuario=cond(term('integraciones.gestion_usuarios', 'ninguna')))
_datos_regla(BACK_FRONT, 'BF05', texto_usuario='Sin autenticación puedes activar Clerk más adelante: regenera y usa `add-authentication`. Si el gateway ya tiene seguridad, solo se informa; no se sustituye.', cuando_usuario=cond(term('integraciones.autenticacion', 'ninguna')))
_datos_regla(BACK_FRONT, 'BF07', texto_usuario='SonarQube: el gate local necesita Java 21 o superior en el PATH y el servidor MCP de Sonar. La IA te pedirá permiso antes de instalarlo y solo comprobará que existen las variables, sin leer sus valores.')
_datos_regla(BACK, 'B18', texto_usuario='JDK del contenedor: la IA propone la carpeta bajo `/opt/` que se deduce del nombre del archivo de `jdk_url` y te la confirma; si no se deduce, te pregunta. No descarga nada.')
_datos_regla(BACK, 'B19', texto_usuario='Credencial de la BD de pruebas: el ID de una credencial «Username with password» de Jenkins, o `null`. Marca «Treat username as secret»; las variables se llaman `DB_HOST_<PERFIL>`, `DB_PORT_<PERFIL>` y `DB_NAME_<PERFIL>`.')
_datos_regla(FRONT, 'F03', texto_usuario='Navegador del agente: elige `true` solo si quieres que la IA compruebe páginas en un navegador y tienes su CLI preparada; si no, `false`. No se instala nada.')
_datos_regla(SQL, 'S05', texto_usuario='Conserva el modelo de gestión de usuarios existente; si aún no hay uno, se recomienda ninguna. Con gestión activa, Clerk debe permitir registro solo por invitación. Mantén el contrato en el orden base → back → front.')

if __name__ == '__main__':
    sys.exit(main())
