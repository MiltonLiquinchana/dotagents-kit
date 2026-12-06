# Guía para la IA: preparar el `.agents` de un proyecto nuevo

> **Para la IA que lee esto.** El usuario te ha abierto en el workspace de **su proyecto** y te ha dado
> la ruta de `dotagents-kit`, la carpeta que contiene este archivo. Tu trabajo:
> 1. escribir **dos archivos** en su proyecto:
>    - `.agents/stack.yaml`, relleno con él a base de preguntas;
>    - `.agents/actualizar.py`, copiado del stack elegido;
> 2. ejecutar `actualizar.py` **una vez**, con su confirmación, para que genere el resto del `.agents`;
> 3. decirle qué sigue: en el back, cómo traer su primer servicio desde Spring Initializr con las
>    versiones y dependencias que eligió.
>
> En esta guía:
> - `<KIT>` es la ruta de `dotagents-kit` que te dio el usuario;
> - `<PROYECTO>` es la raíz del workspace del usuario;
> - `<SOURCES>` es `<KIT>/sources/<carpeta del stack elegido>/.agents`.

- `<TMP>` es una carpeta creada con `mktemp -d` fuera de `<PROYECTO>` para la detección, el formulario y las respuestas. Conserva su ruta durante la preparación.

## Límites

**Escribes solo:**
- `<PROYECTO>/.agents/stack.yaml`;
- `<PROYECTO>/.agents/actualizar.py`;
- dentro de `<TMP>`, `detectado.json`, `formulario.html` y `respuestas.json`.

El resto del `.agents` lo escribe `actualizar.py` en el paso 7. Tú no escribes nada más en el
proyecto: ni otros archivos del `.agents`, ni código, ni `.gitignore`, ni `git init`, ni commits.
Los archivos del formulario van fuera del proyecto y no se versionan con él.

**Lees solo:**
- de `<KIT>`: esta guía, `herramientas/` y, de `sources/*/.agents/`, `stack.yaml`,
  `config/opciones.yaml`, `config/requisitos.yaml`, `config/claves.md`, `actualizar.py`
  y `scripts/servicios.py`;
- de `<TMP>`: la detección, el formulario y las respuestas de esta preparación;
- el archivo de respuestas cuya ruta te dé el usuario, solo para leer ese JSON y guardarlo en
  `<TMP>/respuestas.json`; no explores su carpeta;
- de `<PROYECTO>/.agents/`, después de generarlo: las referencias de Initializr y las precondiciones de
  `bootstrap-project` que usa el paso 8, y las salidas de los comandos de los pasos 7 y 8;
- de `<PROYECTO>`: solo la lista blanca del paso 3, nombres de perfiles y lockfiles,
  ExceptionResponse.java y los literales de pipeline, entornos, manifiestos DevOps y Dockerfiles
  por F/H/I/J; nunca `account/`, `.env*`, secretos ni kubeconfig;
- nombres y metadatos con `ls -la <ruta>`, solo dentro de `<PROYECTO>` o `<KIT>`; nunca sobre
  `account/`, `.env*`, secretos ni kubeconfig. El manual se remite al usuario; tú no lo lees;
- nombres de carpetas de JDK de Jenkins o del desarrollador con `ls -d <carpeta>/*/`, si el usuario
  indica la carpeta, como única excepción de búsqueda fuera de `<PROYECTO>` y `<KIT>`.
  Nunca otros proyectos. La lectura del JSON que el usuario entregue no autoriza ninguna búsqueda.

**Nunca:**
- leas `.env*`, archivos de secretos (`secret*.yaml`, `secrets-*.yaml`), `kubeconfig*`, nada bajo
  una carpeta `account/`, ni la configuración de las herramientas del usuario (`~/.claude.json`,
  `opencode.json`, `~/.codex/`…);
- leas un `application*.yaml`, `application*.yml` o `application*.properties` entero
  (solo con la lista blanca del paso 3);
- ejecutes `actualizar.py` fuera del paso 7, ni con otras opciones que las de ese paso.
  En el paso 4, `formulario.py` carga sus funciones para leer las plantillas y evaluar sus
  condiciones; no ejecuta su `main` ni genera archivos del proyecto;
- instales nada (salvo el MCP de Sonar en 7.6, si lo autorizó en 4.6), uses la red ni ejecutes comandos de base de datos, `kubectl`, Docker o Gradle;
- escribas un valor de credencial. De las credenciales solo se escriben nombres de variables o
  IDs, nunca sus valores. Si el usuario te pega un valor, no lo copies a ningún sitio y
  recuérdale que, si es real, lo rote.

Si algo no encaja con esta guía, **detente y pregunta**.

## Paso 1 — Comprobar el punto de partida

1. Si `<KIT>` no se dio o llega como marcador literal, pídela; no la busques por el disco.
2. Si `<PROYECTO>/.agents/actualizar.py` o `<PROYECTO>/.agents/.generado.json` ya existen, el proyecto ya
   tiene un `.agents` generado. **Detente.** Dile al usuario que no hace falta esta guía: para cambiar
   opciones, edita `.agents/stack.yaml` y ejecuta
   `python3 -I -B .agents/actualizar.py --kit <KIT>`.
3. Si ya existe `<PROYECTO>/.agents/stack.yaml`, sin lo anterior, pregúntale si lo reutilizas como punto de
   partida o empiezas desde la plantilla.
4. Comprueba que `<KIT>/sources/` existe. Si no, la ruta no es la de `dotagents-kit`: pídela otra vez.

## Paso 2 — Elegir el stack

1. Lista los stacks que soporta `dotagents-kit`: para cada `<KIT>/sources/*/.agents/stack.yaml`, el
   valor de `proyecto.stack` y su carpeta. No uses una lista fija: puede haber stacks nuevos.
2. Propón el stack según lo que veas en `<PROYECTO>`, solo por nombres de archivo:

   | Señal en el proyecto | Stack |
   |---|---|
   | `package.json` con `next` en las dependencias | `nextjs` |
   | `build.gradle` y `settings.gradle` en carpetas del primer nivel (un build por servicio) | `springboot` |
   | sobre todo `.sql` o `.dbcnb`, sin `package.json` ni `build.gradle` | `mysql` |

3. Pregunta al usuario y espera su confirmación. Si el proyecto no encaja con ninguno, dile que
   `dotagents-kit` no lo soporta todavía y detente.

## Paso 3 — Detectar valores (solo lista blanca)

Lee `<SOURCES>/stack.yaml`, `config/claves.md`, `config/opciones.yaml` y `config/requisitos.yaml`, si existe.
Aquí solo lee y detecta con esta lista blanca; registra valores, ausencias y discrepancias sin explicar ni
preguntar todavía. Las explicaciones y las preguntas empiezan en el paso 4, después del glosario.

| Stack | Lectura permitida | Para qué |
|---|---|---|
| `nextjs` | `package.json`; nombres de `next.config.*`, `eslint*.config.*`; bloque A para locks raíz | nombre, versión, dependencias, configuración y gestor |
| `nextjs` | nombres de archivos en `controllers/`, `services/`, `repository/`, `domains/` y `app/ui/` | nomenclatura |
| `springboot` | `build.gradle` y `settings.gradle` de cada servicio | Java, Boot, `group` y dependencias |
| `springboot` | `gradle.properties`: `grep -hoE '^[[:space:]]*org[.]gradle[.]java[.]installations[.]paths[[:space:]]*[=:].*' <servicio>/gradle.properties` | solo ruta JDK de desarrollo, sin `-r`, contexto ni continuar líneas con `\` |
| `springboot` | bloque B, desde `<PROYECTO>` | servicios, puertos, context-path y gateway; informa omisiones de puerto o context-path |
| `springboot` | `application*.yaml`, `.yml` y `.properties`, solo bloque C | perfiles, puertos, nombres de variables y estrategia JPA |
| `springboot` | nombres de `application-*.yaml`/`.yml`, bloque D | sufijos, quitando el `active:` de C; si falta, repetir tras confirmar `backend.perfil_local` en el paso 4 |
| `springboot` | solo `ExceptionResponse.java`, bloque E | `api_error.*`; registra si falta el manejador para decidir el contrato en el paso 4 |
| `springboot` | pipeline y Dockerfiles de los servicios de B, bloques F/H/J | IDs, etiquetas, rutas JDK, Slack y entornos; registra ausencias |
| `springboot` | declaraciones `NODO_GENERAL`, `NODO_COMPILACION`, `NODO_DOCKER` y etiquetas literales, F | `devops.nodos.general`, `.compilacion`, `.docker`, respectivamente; otros literales: propone por función y pregunta si dudas |
| `springboot` | nombres de `*Application.java` y estrategia por C | nomenclatura de clase y JPA |
| `mysql` | nombres de carpetas y `.dbcnb`; solo encabezados por G | carpeta y notebooks; G se aplaza hasta excluir datos de prueba en el paso 4 |
| todos | nombres de `devops/` y `Jenkinsfile*`, sin `account/`; en back, solo manifiestos por I | infraestructura; réplicas, recursos, puertos y registry |

**A — Gestor**, desde la raíz: registra si hay varios locks para resolverlo en el paso 4; mientras exista
el sobrante la comprobación previa seguirá avisando:

```bash
find . -maxdepth 1 -type f \( -name 'package-lock.json' -o -name 'pnpm-lock.yaml' -o -name 'yarn.lock' \) -print
```

**B — Servicios**, desde `<PROYECTO>`:

```bash
python3 -I -B <SOURCES>/scripts/servicios.py listar
```

**C — Configuración**: para `.yaml` y `.yml`, solo estas coincidencias. El nombre del proyecto se toma
de `settings.gradle` o de B, nunca de un `name:` genérico. No leas el archivo entero:

```bash
grep -nhoE '^[[:space:]]*(port|context-path|active):[[:space:]]*[^[:space:]]+' <archivo>
grep -oE '\$\{[A-Za-z_][A-Za-z0-9_]*' <archivo>
grep -nhoE 'physical-strategy:[[:space:]]*[^[:space:]]+' <archivo>
```

Para `.properties`, solo las mismas claves y los nombres de variables:

```bash
grep -nhoE '^[[:space:]]*(server[.]port|server[.]servlet[.]context-path|spring[.]application[.]name|spring[.]profiles[.]active)[[:space:]]*=[[:space:]]*[^[:space:]]+' <archivo.properties>
grep -oE '\$\{[A-Za-z_][A-Za-z0-9_]*' <archivo.properties>
```

**D — Sufijos**: usa el `active:` de C como `<perfil-local>`; si falta, aplaza D hasta confirmar
`backend.perfil_local` en el paso 4 y repítelo entonces. Sin resultados, no hay qué detectar:

```bash
find <servicio>/src/main/resources -maxdepth 1 -type f \( -name 'application-*.yaml' -o -name 'application-*.yml' \) -print | sed -E 's@.*/application-@@; s/\.ya?ml$//' | grep -vFx -- '<perfil-local>'
```

**E — Contrato de errores**: el contexto de ocho líneas solo se permite en ese archivo; si no basta, anótalo para el paso 4:

```bash
find <servicio>/src -type f -name 'ExceptionResponse.java' -print
grep -n -A 8 -E 'record[[:space:]]+ExceptionResponse[[:space:]]*\(' <ExceptionResponse.java>
```

**F/H/I/J — DevOps del back**, desde `<PROYECTO>`: F lee solo IDs (`credencial_kubeconfig`,
`credentialsId`), `credBd`, `slackChannel`, `PIPELINE_JAVA_HOME` y etiquetas; H, solo el mapa
entre `def getEnvironments()` y la primera línea `^}`; I, manifiestos; J, Dockerfiles de B.
Sustituye `<jenkinsfile>` por una ruta explícita de `devops/Jenkinsfile*` o la indicada; repite si hay
varias. Sustituye `<Dockerfiles-de-los-servicios-de-B>` por sus rutas explícitas (ninguna sin servicios). Con un pipeline fuera de `devops/`, adapta
solo la raíz del `find` a su carpeta. Si no hay pipeline, usa `'-'` como primer argumento y
registra esa ausencia. Si no existe la carpeta DevOps, omite el `find` y pasa `manifiestos=()`.
No amplíes archivos ni claves. Se excluyen líneas con `$` y marcadores `<…>` o `__…__`. En YAML
y Dockerfile se corta antes de `#`; en Groovy, solo antes de `//` fuera de comillas (se conserva
`#mi-ci`). Solo `credBd` y `slackChannel` vacíos se muestran como `null`. Si H no devuelve entradas
ni claves (mapa ausente o sin rellenar), registra la ausencia.

```bash
mapfile -d '' manifiestos < <(find devops -mindepth 3 -maxdepth 3 -type f \( -name 'deployment-*.yaml' -o -name 'service-*.yaml' \) -not -path '*/account/*' -print0 | sort -z)
python3 -I -B - '<jenkinsfile>' <Dockerfiles-de-los-servicios-de-B> "${manifiestos[@]}" <<'PY'
import re, sys
from pathlib import Path
q = r'''(?:'[^']*'|"[^"]*")'''
literal = q + r'|true|false'
def value(s):
    return s[1:-1] if s[:1] in ("'", '"') else s
def emit(path, n, text):
    print(f'{path}:{n}:{text}')
for arg in sys.argv[1:]:
    if arg == '-': continue
    path = Path(arg)
    inside = False
    pending = None
    for n, raw in enumerate(path.read_text(errors='replace').splitlines(), 1):
        pipeline = path.name.startswith('Jenkinsfile') or arg == sys.argv[1]
        if pipeline:
            s = re.sub(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|//.*""",
                       lambda m: '' if m[0].startswith('//') else m[0], raw).rstrip()
            if re.match(r'^}', s): inside = False
            if re.search(r'\bdef\s+getEnvironments\s*\(\s*\)', s): inside = True
        else: s = raw.split('#', 1)[0].rstrip()
        if '$' in raw or re.search(r'<[^>]*>|__[A-Z_]+__', raw): continue
        if path.name.startswith(('deployment-', 'service-')):
            m = re.fullmatch(r'\s*(replicas|requests|limits|cpu|memory|nodePort|port|image):\s*(.*?)', s)
            if not m: continue
            key, v = m.groups()
            if key in ('requests', 'limits'):
                pending = (n, s) if not v else None
                continue
            if key == 'port' and not path.name.startswith('service-'): continue
            if not re.fullmatch(q + r'|[^\s\'"{}\[\]]+', v): continue
            if key == 'image':
                if '/' not in value(v): continue
                s = 'image: ' + value(v).split('/', 1)[0]
            if key in ('cpu', 'memory') and pending:
                emit(path, *pending); pending = None
            emit(path, n, s)
        elif path.name == 'Dockerfile':
            for pattern in (r'\bcurl\s+-L\s+([^\s;\\]+)', r'^\s*ENV\s+JAVA_HOME=([^\s;\\]+)\s*$'):
                m = re.search(pattern, s)
                if m: emit(path, n, m.group(0).strip())
        else:
            patterns = (rf'\b(?:NODO_GENERAL|NODO_COMPILACION|NODO_DOCKER|credBd|slackChannel|PIPELINE_JAVA_HOME)\s*=\s*{q}(?=\s*;?\s*(?://.*)?$)',
                        rf'\b(?:credencial_kubeconfig|credentialsId)\s*:\s*{q}(?=\s*(?:[,)]|$|//))',
                        rf'\blabel\s+{q}(?=\s*(?:$|}}|//))|\bnode\(label:\s*{q}\)')
            for pattern in patterns:
                for m in re.finditer(pattern, s):
                    text = m.group(0)
                    if inside and text.startswith('credencial_kubeconfig'): continue
                    if re.fullmatch(rf'(credBd|slackChannel)\s*=\s*(?:\'\'|"")', text):
                        text = text.split('=')[0].strip() + ' = null'
                    elif re.search(r'''(?:''|"")\)?$''', text): continue
                    emit(path, n, text)
            if inside:
                entry = rf'\s*(?:[\w-]+|{q})\s*:\s*\[\s*'
                field = rf'\s*(?:rama|sufijo|credencial_kubeconfig|imagen|desplegar|carpeta)\s*:\s*(?:{literal})\s*,?\s*'
                if re.fullmatch(entry, s) or re.fullmatch(field, s): emit(path, n, s)
PY
```

**G — SQL**: no ejecutes este bloque hasta identificar y excluir los datos de prueba en el paso 4.
Sobre cada notebook permitido, devuelve solo tipo/nombre de objeto, sin definidor ni filas de datos:

```bash
grep -ihoE 'CREATE[[:space:]]+(OR[[:space:]]+REPLACE[[:space:]]+)?((ALGORITHM[[:space:]]*=[[:space:]]*[^[:space:]]+|DEFINER[[:space:]]*=[[:space:]]*[^[:space:]]+|SQL[[:space:]]+SECURITY[[:space:]]+(DEFINER|INVOKER))[[:space:]]+)*(TEMPORARY[[:space:]]+|UNIQUE[[:space:]]+|FULLTEXT[[:space:]]+|SPATIAL[[:space:]]+)?(TABLE|PROCEDURE|FUNCTION|VIEW|TRIGGER|EVENT|INDEX)[[:space:]]+(IF[[:space:]]+NOT[[:space:]]+EXISTS[[:space:]]+)?(`?[[:alnum:]_]+`?\.)?`?[[:alnum:]_]+`?' <notebook-permitido.dbcnb> | grep -ioE '(TABLE|PROCEDURE|FUNCTION|VIEW|TRIGGER|EVENT|INDEX)[[:space:]]+(IF[[:space:]]+NOT[[:space:]]+EXISTS[[:space:]]+)?(`?[[:alnum:]_]+`?\.)?`?[[:alnum:]_]+`?'
```

El issuer de Clerk no se busca. Registra los comandos fallidos o sin salida para resolverlos en el paso 4;
**no abras el archivo para averiguarlo**, ni amplíes el alcance o el contexto permitido.

## Paso 4 — Decidir con el formulario

Las decisiones se toman en un formulario local y las comprueba `formulario.py`. No necesitas
Node, npm ni instalar nada para este paso. Las fichas salen de `<SOURCES>/config/claves.md`;
los valores permitidos, requisitos y condiciones salen de la plantilla. Lo detectado es una
propuesta con su origen, no una respuesta: el usuario debe elegir conservarlo o cambiarlo.

### 4.1 — Preguntas previas que no son claves

- En SQL, lista primero los nombres de notebooks y pregunta cuál contiene datos de prueba.
  Ese y sus alias no se abren nunca. Si duda, excluye también nombres con `datos`, `seed` o
  `prueba` (sin distinguir mayúsculas), salvo los que confirme como permitidos. Solo entonces
  ejecuta G sobre los restantes y completa la detección; nunca sobre los excluidos.
- Si hay varios locks, pregunta cuál vale. La retirada del sobrante corresponde a una tarea
  posterior aprobada; no lo borres durante esta preparación.
- En back, si hay varios pipelines, pregunta cuál ejecuta antes de completar F/H sobre ese
  archivo. Para las etiquetas pregunta «¿todo en un nodo?»; el formulario pedirá una etiqueta
  confirmada para las tres funciones o cada etiqueta por separado, según la respuesta.
  Sin pipeline propone `devops/Jenkinsfile`; cambiar esa ruta no renombra el archivo ni su Script Path.
- Si reutilizas un stack con `devops.rama_despliegue` y `devops.entorno`, propón convertirlos en
  una entrada de `devops.entornos` y pregunta por los demás entornos; no decidas tú los valores.
- Registra comandos fallidos o sin salida y diferencias sin ampliar la lista blanca del paso 3.
  Si falta `backend.perfil_local`, repite D solo después de que el usuario lo elija, para
  completar los sufijos detectables. Si cambia la detección después de generar, regenera.

Estas preguntas no necesitan ficha de clave. Punto de partida y elección de stack no cambian.

### 4.2 — Preparar y entregar el formulario

1. Crea `<TMP>` con `mktemp -d`, fuera de `<PROYECTO>`.
2. Escribe `<TMP>/detectado.json` con el contrato de `herramientas/formulario.py`: por clave,
   valor tipado, `archivo:línea` y diferencias cuando existan; en contexto, solo los hechos del
   paso 3 y las decisiones previas. Lo obtenido por nombre con `find` lleva origen `ruta (nombre)`;
   nunca una línea inventada. No guardes credenciales ni información de otros proyectos.
3. Ejecuta:

   `python3 -I -B <KIT>/herramientas/formulario.py generar --sources <SOURCES> --detectado <TMP>/detectado.json --salida <TMP>/formulario.html`

4. Si falla, muestra el error y resuélvelo sin modificar las plantillas. Si indica
   «formulario compilado desactualizado; avisa al mantenedor», detente y avisa: no recompiles
   ni instales dependencias en el proyecto del usuario.
5. Dale al usuario la ruta de `<TMP>/formulario.html`. Si tu herramienta permite abrirla,
   ofrece `xdg-open` u `open` y ejecútalo solo tras su sí. También puede abrir el archivo por su
   cuenta. Indícale que ninguna opción está marcada, que cada ficha permanece visible y que
   al final puede copiar las respuestas o descargar `respuestas.json`. Si el portapapeles
   falla en `file://`, dispone del área de texto de respaldo.

El formulario muestra el glosario antes de las decisiones y sigue las secciones y campos de
`stack.yaml`; en back y front, autenticación va antes de gestión de usuarios. No pregunta
`version_esquema`, `proyecto.stack`, `backend.build`, `frontend.framework`, `base_de_datos.motor`
ni los tres `documentacion.modelo_*`: conserva las constantes y deja los modelos en `null`.
Informa en una línea que esos modelos opcionales permiten fijarlos más adelante.

Las fijadas por una respuesta o requisito muestran valor y causa, sin pregunta. Una detección
coincidente con la plantilla no fija nada. Las dependientes inactivas se ocultan y se quitan de
la configuración final; al reactivar la opción, el generador nombrará las claves por añadir.
En back y front, con autenticación ninguna, gestión de usuarios queda en ninguna sin preguntar.
Con infraestructura ninguna se quita toda `devops.*` salvo infraestructura; sin Clerk se
quitan sus issuer y variables; se respetan todas las `requerida_con`.

El formulario distingue «detectado», «valor por defecto» y «hay que decidirlo». URLs, registry,
Slack, rutas, nombres de base y claves Sonar de plantilla no se presentan como datos del
usuario. Conserva las fichas completas, sus ejemplos, el cuerpo de error con y sin código y
las consecuencias de cada opción. Cada opción permitida lleva párrafo:

- «Si eliges `X`» explica esa opción.
- «Si conservas …» con ejemplo literal `X` pertenece a `X`. Si no tiene «Si eliges» propio,
  se muestra como «Si eliges `X`», cuerpo intacto precedido de «Ejemplo de la ficha:».
- Si lo detectado es `X`, el título es «Si conservas `X`» y la opción lleva **Detectado:** con
  archivo y línea. Detectar otra opción no elimina el párrafo de `X`.
- Si falta párrafo para una opción, se muestra «La ficha no explica esta opción; revisa
  «Para qué se usa»». No inventes su texto.
- En texto libre, «Si conservas» con literal es un ejemplo, no una opción. Con detección
  inequívoca se titula «Si conservas `<valor>`» y lleva **Detectado:** con archivo y línea;
  el cuerpo conserva «Ejemplo de la ficha:». Sin detección, se titula «Si eliges `<ejemplo>`»
  y el cuerpo lleva «Ejemplo de la ficha:», sin presentarlo como un dato detectado.
- En «Dónde se ve», los ejemplos llevan «Ejemplo de la ficha:». Solo el paso 3 acredita
  datos del proyecto y siempre con su evidencia.

Las versiones son aquellas con las que el usuario trabajará. Con código existente se
recomienda la detectada citando Gradle o package.json y no se habla de crear ni de Initializr;
sin código, son las de la creación futura. Java es la versión mayor. La ruta de desarrollo,
la del nodo de Jenkins y la del contenedor son decisiones distintas de la misma mayor.
Cambiar versiones respecto de lo detectado requiere el aviso de `change-version` del paso 5.
`backend.group` es el group y la raíz de paquetes Java: propón el detectado en Gradle o
acuerda uno sin guiones, con letras, números, guiones bajos y puntos, e identificadores Java
válidos. Sin servicios será el Group de Initializr.
Nomenclatura conserva los comodines y dominios del comentario; sin detección propone su
recomendado, sin elegirlo por el usuario.

Gestión de usuarios distingue ninguna (sin módulo), organizaciones (invitación a una organización
de Clerk) y aplicación (invitación sin organizaciones). Con módulo recomienda conservar el modelo
detectado; sin módulo recomienda ninguna. Sus requisitos se aplican sin aceptar combinaciones incompatibles.

En SQL se propone `conexiones: {}`; solo se añade una conexión si el usuario lo pide
expresamente. Los nombres MCP son los que él indica, sin leer configuración de herramientas.
Open Notebook es obligatorio para las tareas; no preguntes si funciona ni leas su
configuración. API, nombre de variable password y timeout son decisiones separadas.

### 4.3 — Recibir y validar respuestas

El usuario pega el JSON copiado o indica la ruta del archivo descargado. Guarda ese JSON en
`<TMP>/respuestas.json`, sin inspeccionar otros archivos. No copies un valor de credencial
que pegue en el chat: pide su nombre de variable o ID y recuerda rotarlo si era real.

Ejecuta:

`python3 -I -B <KIT>/herramientas/formulario.py validar --sources <SOURCES> --detectado <TMP>/detectado.json --respuestas <TMP>/respuestas.json`

- Salida 2: entrada inválida; muestra el mensaje de stderr y corrige la entrada.
- Salida 1: hay pendientes; sigue 4.4. Si la única línea es `PENDIENTE huella`, explica que
  cambió el catálogo, la detección o la app, regenera y pide respuestas del formulario actual.
- Salida 0: conserva el JSON de `valores`, `quitadas` y `fijadas` y pasa a 4.6.

No declares completas las respuestas por el aspecto del formulario. Python es la autoridad.
Las respuestas conservan su tipo JSON y anidamiento; las listas no son cadenas de texto.

### 4.4 — Resolver solo los `PENDIENTE` en el chat

Pregunta una decisión por vez y espera respuesta. Sigue las secciones de stack y autenticación
antes de gestión. Pregunta solo pendientes vigentes, con sus controladoras antes de las
dependientes; al cambiar una controladora, vuelve a validar antes de preguntar el resto.
Las únicas agrupaciones son rama/imagen/desplegar de un entorno, compartir/separar credencial
con sus IDs, y recursos/nodePorts por entorno desplegable. CORS e issuer van por separado.
Al personalizar recursos, pregunta un dato cada vez. No pidas «por texto: 1)… 2)…» ni repitas
lo elegido: cita lo decidido y pide lo pendiente.

**No hay pregunta sin explicación.** Antes de cada primera pregunta de clave, lee su ficha
entera desde `## <clave>` hasta el siguiente encabezado o fin de archivo; en mapas usa
`{nombre}`. No la cortes por número de líneas. Las marcas del cuerpo no terminan la ficha:
evalúa sus fragmentos con las respuestas actuales. Conserva todas sus etiquetas literales
en negrita, listas y párrafos, incluidos **Cambiarla después:** y cada **Si …:**. No inventes
etiquetas que no tenga. Aplica a sus opciones y ejemplos exactamente las reglas de 4.2,
incluida la conservación del párrafo de X al detectar otra opción y el aviso de párrafo ausente.

El bloque va en el mismo mensaje que la pregunta, un bloque por cada clave agrupada. Si usas
herramienta de preguntas, escribe y comprueba primero en ese turno todos esos bloques;
nunca encadenes la siguiente llamada sin texto previo. Informa antes las nuevas fijadas con
valor y causa y luego muestra la ficha de la siguiente pregunta. Un aviso o una línea dentro
de la herramienta no sustituye el bloque. La pregunta resume para qué se usa y cada opción
explica su consecuencia; con herramienta incluye la línea detectada en el enunciado.

Ofrece solo valores permitidos, sin huecos como `<ruta>`, duplicados ni alternativas
inventadas. Si solo hay un dato detectado que proponer, pregunta en texto con ficha completa:
«Detectado: `<valor>` (`archivo:línea`). Responde «sí» para conservarlo o escribe otro valor.»
No hagas una pregunta de una sola opción ni añadas Other para salvar límites de la herramienta.
Para números muestra literal y unidad o usa letras; si responde un número suelto y había
opciones, confirma el literal antes de registrarlo. Si Other o la respuesta libre no decide
lo preguntado, aclara qué aplica. Una ruta no decide si el nodo es local o remoto.

Una confirmación abreviada solo vale si ya mostraste la ficha: repite el uso y la consecuencia.
La primera pregunta nunca es una confirmación. Si falta cualquier bloque, muéstralo primero.
No cites conversaciones anteriores a esta preparación ni claves inexistentes.

Para Slack, nodos, registry, URLs, CORS, issuer e IDs existentes pide libre con ejemplo neutro,
sin derivarlo del nombre del proyecto o carpeta. Solo propone un dato detectado con evidencia.
Para credenciales nuevas puedes ofrecer `jenkins-kubeconfig-file` compartida o `kubeconfig-dev`
y `kubeconfig-main` separadas: «créala en Jenkins con exactamente este ID»; o aceptar otro ID.
No preguntes primero si ya existen; los IDs confirmados van por entorno. Solo guarda nombres
de variables, nunca sus valores. Con gestión organizaciones en back ofrece añadir opcionalmente
`CLERK_DEFAULT_INVITER_USER_ID`. Si parece secreto, no lo copies y pide el nombre.

En DevOps conserva los literales y orígenes F/H/I/J. CredBd, slackChannel, PIPELINE_JAVA_HOME,
curl y ENV JAVA_HOME corresponden a sus claves de credencial BD, Slack, JDK nodo, URL JDK y
JDK contenedor; carpeta de H es contexto y ephemeral-storage se ignora. Con varios bloques
resources muestra todos por líneas y pregunta: no elijas uno. Del servicio gateway toma su
nodePort; de los demás calcula base = nodePort − (puerto de B − 8080) y enseña el cálculo.
Si difieren bases, recursos, réplicas o registry, muestra todas las lecturas y pregunta.
CORS e issuer no se detectan; su ausencia es esperada.

En entornos, la rama es exacta o un prefijo `xxx/*`, sin solaparse con otro entorno.
Elige los nombres de entorno y sus campos en orden; el nombre es su carpeta `devops/<nombre>/`.
Construir publica una imagen nueva; promover reutiliza una probada.
Solo ofrece construir/promover y como máximo un constructor. Promover fija
desplegar true; informa la causa. Sin desplegar no se preguntan recursos, puertos, CORS ni
issuer. No mantengas una entrada sin acciones: quítala si esa rama solo compila y analiza.
Pregunta sufijo para todos, incluido development. CORS y puerto gateway solo con gateway;
issuer solo con Clerk. Conserva todas las condiciones de despliegue.

Para CORS/issuer de un entorno puedes ofrecer reutilizar una respuesta equivalente ya
confirmada aquí: cita valores y clave origen; prefiere entorno anterior y, si no, la local.
Explica local en el navegador del usuario frente al front desplegado/issuer del entorno.
Conserva libre siempre. Solo ofrece reutilizar CORS no vacío HTTP(S), sin ruta/barra final ni
localhost, 127.0.0.1, ::1 o IP privada, incluido el primer entorno. Si no cumple, cita por qué
es local/privado o tiene formato incorrecto y pide libre. El issuer reutilizable es HTTPS
sin barra final y nunca lleva recomendación automática. No relajes las condiciones de uso.

Con null, ninguna, false o lista vacía permitidos explica **Cambiarla después**; no inventes
null en una obligatoria. La gestión ninguna y la autenticación ninguna se pueden activar
después cambiando stack, regenerando y usando respectivamente add-user-management (base →
back → front) y add-authentication; este último no cambia la seguridad que ya tenga el gateway.
Con gestión activa avisa registro Clerk solo por invitación y capacidad de administrar sin
roles. Infraestructura ninguna se activa después añadiendo lo que nombre el generador y
regenerando; los artefactos los propone un workflow con plan aprobado.

Con cada respuesta actualiza el JSON anidado, conservando la huella actual, y vuelve a
validar. No preguntes las que ya están resueltas o que se hayan vuelto inactivas. Termina el
bucle solo con salida 0.

### 4.5 — Sin navegador

Si no hay navegador o el usuario prefiere el chat, escribe exactamente `{}` en respuestas.json
y ejecuta validar. Este modo no comprueba huella y enumera todas las preguntables potenciales.
Muestra una vez el glosario antes de la primera pregunta y sigue el mismo bucle 4.4: empieza
por las controladoras, guarda la primera respuesta dentro del sobre de la línea `SOBRE esperado`
(con la huella actual) que imprime ese validar, y revalida para preguntar solo las activas. No rellenes el resto con valores de plantilla.

### 4.6 — Comprobaciones interactivas después del formulario

Estas comprobaciones no las puede hacer un HTML local. Hazlas también en modo chat:

- Si una respuesta libre distinta de proyecto.nombre coincide con el nombre del proyecto o
  carpeta, confirma que sea el dato real antes de registrarlo como definitivo.
- Para JDK desarrollo usa la detección permitida; con varias rutas resuelve diferencias; sin
  ella pide ruta o null. Para buscar, solo `ls -d <carpeta>/*/` de la carpeta que indique.
  Null no escribe ni modifica org.gradle.java.installations.paths y vale sin DevOps.
- Para JDK contenedor propone la carpeta deducible del tar bajo /opt y pide confirmación;
  si no puedes deducirla, pregunta sin descargar ni inventarla. Pregunta si el nodo de
  compilación es esta máquina: local, pide carpeta y lista solo nombres; remoto, avisa que no
  puedes comprobarlo y pide la ruta como existe allí, con bin/javac. Comprueba con el usuario
  que las tres instalaciones corresponden a la mayor de Java elegida.
- Si los entornos comparten clúster, avisa el consumo conjunto antes de recomendar recursos.
  Recuerda las funciones de los nodos: general checkout/gates/despliegue/Slack; compilación
  build/Sonar; Docker imágenes. La compilación de reserva en el nodo Docker ocupa otro
  ejecutor; si las tres etiquetas coinciden necesita al menos tres libres. Jenkins usa la
  ruta JAVA_HOME del nodo sin configurar un JDK en su administración. Cambiar la ruta del
  Jenkinsfile no lo renombra ni cambia su Script Path.
- Con credencial BD explica que es un ID Jenkins Username with password y recomienda Treat
  username as secret. El nodo define DB_HOST_<P>, DB_PORT_<P> y DB_NAME_<P>, P en mayúsculas
  del perfil local, en el formato JDBC de la plantilla. Los servicios comparten la base de
  pruebas de ese perfil. Sin credencial no se inyectan esas variables; no pidas sus valores.
- Con codebase_memory true pregunta si está instalada la CLI codebase-memory-mcp. Si no,
  ofrece false o muestra, sin ejecutarlo:
  `curl -fsSL https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh | bash -s -- --skip-config`.
  El índice es local y se crea por clon o worktree.
- En back y front informa Java ≥21 del PATH y pide permiso para el instalador de SonarQube
  del paso 7.6, después de validate: `cd "<PROYECTO>" && node .agents/scripts/instalar-sonar-mcp.mjs`.
  Descarga el servidor oficial con huella fijada en ~/.dotagentskit, licencia SONAR
  Source-Available License v1.0. Comprueba solo presencia de SONARQUBE_URL y SONARQUBE_TOKEN,
  sin mostrar ni leer valores; si faltan pide exportarlas en el entorno de la herramienta.
  No preguntes nombre MCP ni URL para stack, ni leas configuración del agente. Si no autoriza,
  informa el bloqueo y no instales. Un SONARQUBE_MCP_JAR propio existente y legible permite
  usar su instalación. Este permiso no se solicita ni se ejecuta dentro del formulario.
- En front confirma si quiere verificar la feature tras la prueba de humo y si tiene CLI
  agent-browser y navegador preparados. Si no quiere o no tiene CLI usa false, sin instalar.
  True activa preflight de CLI y diagnóstico local. La app debe apuntar a API de desarrollo;
  con Clerk, instancia de desarrollo, Test mode y código por correo. Remite al apartado
  «Usuario de prueba de Clerk» del manual para los pasos únicos, sin repetirlos. Protección
  bots activa deja el paso bloqueado con la acción que debe hacer el usuario.
- Si una versión elegida difiere de lo detectado conserva el aviso change-version para el
  paso 5 y el cierre; no cambies código durante la preparación.

Si una comprobación cambia una respuesta, actualiza respuestas.json y valida otra vez hasta
salida 0. No añadas al stack los permisos ni las respuestas no clave.

### 4.7 — Pasar a revisión

Con salida 0 y las comprobaciones resueltas, sigue en el paso 5 con valores, quitadas y fijadas.
Muestra la configuración y las causas de los cambios. Al escribirla en el paso 6 conserva
orden y comentarios: las listas van como `[valor1, valor2]`; conexiones vacío va en la misma
línea (`conexiones: {}`), quitando solo sus entradas y manteniendo comentarios. Retira las
heredadas herramientas.documentacion y, en back, sonarqube.project_key_patron y
devops.jdk_herramienta. Completa JDK desarrollo y, con Jenkins/Kubernetes, pipeline y nodos.
No escribas estos cambios antes del sí explícito del paso 5. Validar respuestas no sustituye
la simulación ni las autorizaciones del paso 7.

## Paso 5 — Revisar con el usuario

1. Enseña el `stack.yaml` completo y una tabla de cambios frente a la plantilla: clave, antes, después y
   motivo, incluido cada `null` y cada clave quitada.
2. Comprueba que no haya credenciales ni valores de plantilla sin confirmar. La comprobación de formato
   completo la hace la simulación del paso 7.1; no declares que valida antes de ejecutarla.
3. Si no puedes confirmar que mostraste el bloque de alguna clave de la tabla (por ejemplo, porque la
   sesión se compactó), muestra su **En resumen:** y su **Qué pasa si está mal:** antes de pedir el sí;
   no vuelvas a preguntarla salvo que el usuario quiera cambiarla.
4. Si eligió versiones distintas de las detectadas, explica que necesitará `.agents/workflows/change-version.md` para alinear el
   código o que el usuario ajuste `stack.yaml`. Conserva este aviso también en el cierre.
5. **Espera un sí explícito.** Si pide cambios, aplícalos y vuelve a enseñarlo.

## Paso 6 — Escribir los dos archivos

1. **`<PROYECTO>/.agents/stack.yaml`:** parte de la plantilla; cambia los valores y quita o añade solo las
   claves y entradas del paso 4: sin uso, `conexiones`, entornos, `CLERK_DEFAULT_INVITER_USER_ID` y
   `herramientas.documentacion`. Conserva el orden y los comentarios de las demás líneas; nunca credenciales.
2. **`<PROYECTO>/.agents/actualizar.py`:** copia `<SOURCES>/actualizar.py` **añadiendo esta línea como
   segunda línea**, justo debajo de `#!/usr/bin/env python3`:

   ```
   # generado automáticamente; no editar aquí: los cambios se hacen en el repositorio de origen (sources)
   ```

   Así la copia es idéntica a la que generará el script, y en la primera ejecución no preguntará si
   sobrescribirse. Comprueba con `diff <SOURCES>/actualizar.py <PROYECTO>/.agents/actualizar.py` que la
   única diferencia es esa línea añadida tras la línea 1.

No crees ningún otro archivo.

## Paso 7 — Generar el `.agents`

En los pasos 7 y 8, cada orden con ruta relativa se ejecuta con `cd "<PROYECTO>" && <orden>` en la
misma llamada: sustituye `<PROYECTO>` por la ruta absoluta entre comillas. No uses un `pwd` aparte.
Las únicas órdenes que escriben en estos pasos son la generación con `--si` de 7.3 y la instalación
sin `--comprobar` de 7.6. Ejecuta cada una una vez; antes de repetirla por cualquier motivo, comprueba
su estado sin escribir, como se indica en esos puntos.

1. Ejecuta la simulación: valida el `stack.yaml` completo antes de generar y no escribe.
   Sin `--simular`, el generador no simula: sin acciones pendientes reescribe `.agents/.generado.json`
   sin preguntar. La simulación siempre lleva `--simular`.
   Resume su salida con estos comandos; conserva las salidas y fallos para el reporte final:

   ```bash
   cd "<PROYECTO>" && python3 -I -B .agents/actualizar.py --kit <KIT> --simular 2>&1 | grep -E '^(crear|modificar|borrar): ' | cut -d: -f1 | sort | uniq -c
   cd "<PROYECTO>" && python3 -I -B .agents/actualizar.py --kit <KIT> --simular 2>&1 | grep -E '^(falta en tu stack.yaml|ya no se usa|BLOCKED|ERROR|crearía)|existe y no lo generó|omitido:'
   ```

   Enséñale cuántos archivos crea, modifica y borra, y las líneas del segundo comando: avisos de claves,
   bloqueos y la nota de `rules/project.md`. Si el primer comando no devuelve nada y el segundo tampoco,
   ejecuta para mostrar las últimas 20 líneas:

   ```bash
   cd "<PROYECTO>" && python3 -I -B .agents/actualizar.py --kit <KIT> --simular 2>&1 | tail -n 20
   ```

2. Si hay un `BLOCKED` o un aviso, explícaselo, corrige con él `stack.yaml` (vuelve al paso 5) y repite la
   simulación. No sigas con avisos sin resolver.
3. Pídele un **"sí" explícito** para generar. Con el sí, ejecuta una vez:

   ```bash
   cd "<PROYECTO>" && python3 -I -B .agents/actualizar.py --kit <KIT> --si
   ```

   `--si` responde a la confirmación del script y sobrescribe sin preguntar. Si la simulación mostró
   «existe y no lo generó» (por ejemplo, un `AGENTS.md` que ya traía el proyecto o que creó otra
   herramienta), no ejecutes `--si` todavía: dile qué archivo es, que se reemplazará entero y que su
   contenido propio puede ir después a `rules/project.md`. Sigue solo cuando él lo haya guardado o
   movido por su cuenta, o te diga expresamente que lo sobrescribas. La prohibición de `--si` se refiere solo al estado inicial del paso 1:
   si allí ya existía un `.agents` generado, esta guía se detiene; no lo fuerces.
   Si no sabes si la generación con `--si` llegó a ejecutarse (sesión compactada, herramienta cortada u
   orden fallida), no la relances: ejecuta la simulación de 7.1 y comprueba si existe el registro:

   ```bash
   cd "<PROYECTO>" && if test -f .agents/.generado.json; then printf 'registro presente\n'; else printf 'registro ausente\n'; fi
   ```

   - Sin `crear:`/`modificar:`/`borrar:` y con `.agents/.generado.json` presente, la generación está hecha:
     sigue con 7.5. Si se perdió la salida, aplica 7.4 y decláralo también en el reporte; no repitas la
     generación para recuperarla. La lista de variables la verá el usuario la próxima vez que regenere.
   - Con acciones pendientes, la generación está a medias: enséñalas, resuelve los avisos según 7.2,
     pide otro «sí» explícito y ejecuta 7.3 una vez.
   - Si falló porque el directorio no era `<PROYECTO>` (por ejemplo, «No such file» de la ruta del
     generador), ejecútala una vez con el `cd` correcto. Si escribió algo en otro directorio, informa
     la ruta y no lo borres.
   Estas comprobaciones prevalecen sobre el paso 1: un `.agents/.generado.json` creado por 7.3 durante
   esta guía no es un `.agents` previo. No afectan a la repetición legítima tras un `BLOCKED` de 7.5.
4. Enséñale la lista final de **variables de entorno** que imprime el script: solo nombres y si están
   "definida" o "no definida" en tu terminal, que puede no ser la suya. El script nunca muestra valores;
   tú tampoco los pidas. Si su salida se perdió, di «la salida de `--si` no está disponible» y basa el
   reporte en el siguiente recuento, la simulación y `validate`, sin inferir variables ni acciones perdidas:

   ```bash
   cd "<PROYECTO>" && find .agents -type f | wc -l
   ```

5. Ejecuta `validate` para enseñar los avisos que la simulación no muestra, como `PERFIL_LOCAL` y `JDK_STACK`.
   La simulación ya comprobó el formato completo; no repitas una lista de reglas en esta guía.

   | Stack | Comando |
   |---|---|
   | `springboot`, `nextjs` | `cd "<PROYECTO>" && node .agents/scripts/stack.mjs validate` |
   | `mysql` | `cd "<PROYECTO>" && python3 -B -E .agents/scripts/stack.py validate` |

   Si devuelve `BLOCKED`, corrige `stack.yaml`, repite 7.1–7.2, pide otro «sí» y ejecuta el comando de 7.3.
   Esta repetición pertenece a la generación iniciada por la guía; valida de nuevo y repite hasta que pase.
6. Solo en back y front, si el usuario autorizó la instalación del MCP de Sonar en el paso 4.6,
   ejecútala una vez después de `validate`:

   ```bash
   cd "<PROYECTO>" && node .agents/scripts/instalar-sonar-mcp.mjs
   ```

   Antes de repetirla por cualquier motivo, comprueba su estado sin escribir:

   ```bash
   cd "<PROYECTO>" && node .agents/scripts/instalar-sonar-mcp.mjs --comprobar
   ```

   Con `OK`, no la repitas. Si no da `OK`, informa el diagnóstico antes de reintentar la instalación
   autorizada. Sin autorización no instales; conserva el bloqueo en el reporte.

## Paso 8 — Reporte y siguientes pasos

El reporte final se basa solo en salidas mostradas, citando el comando de cada afirmación:

- de `cd "<PROYECTO>" && python3 -I -B .agents/actualizar.py --kit <KIT> --si` (paso 7): archivos creados, modificados
  y borrados, agrupados por tipo, opciones activas y variables definida/no definida, nunca valores;
  si se perdió esa salida, di «la salida de `--si` no está disponible» y usa el recuento de 7.4,
  la simulación y `validate`; no relances la generación ni presentes ese recuento como archivos creados;
- de `validate` (paso 7.5): resultado literal y todos sus avisos; no ocultes comandos fallidos;
- de la instalación autorizada del MCP de Sonar (paso 7.6), si aplica: resultado y bloqueos;
- en back, de `cd "<PROYECTO>" && python3 -I -B .agents/scripts/servicios.py listar`: servicios sin puerto o context-path,
  con su remedio en un plan de `.agents/workflows/incorporate-service.md`; usa la detección permitida para justificar omisiones;
- en back, de `cd "<PROYECTO>" && python3 -I -B .agents/scripts/servicios.py nombres`: muestra por servicio la clave Sonar y su origen para compararla con SonarQube;
  prioridad: systemProp del servicio, propiedad literal del build, group:nombre, o nombre; si no es determinable, muestra el motivo.
  Una propiedad fuera del repositorio puede cambiar la clave efectiva y este cálculo no la ve; no consultes SonarQube durante la guía.
  Si trae `sonarqube.project_key_patron` o `devops.jdk_herramienta`, indica quitarlas; las nuevas claves obligatorias bloquean hasta completarlas.
- de `cd "<PROYECTO>" && git status --short`: qué falta confirmar o ignorar, por ejemplo `logs/` sin ignorar.
No escribas «no existe X» sin un comando mostrado que lo respalde. Ante ausencia o conexión fallida
inesperada, comprueba la ruta exacta con `ls -la <ruta>`, solo dentro de `<PROYECTO>` o `<KIT>`, nunca sobre `account/`, `.env*`, secretos ni kubeconfig; sospecha del aislamiento de la herramienta y pide
repetir el comando fuera de él antes de pedir que arranque un servicio. No uses la red durante esta guía, salvo el instalador autorizado del paso 7.6.

El reporte incluye siempre la siguiente lista en este orden, indicando qué condiciones se cumplen y
por qué. Antes de los prompts, explica en ese mismo reporte cómo lanzar los workflows: abre una
**sesión nueva** de tu IA en la raíz del proyecto. El agente lee `AGENTS.md` al empezar: abre otra sesión
después de preparar, fusionar o cambiar de rama. Crea antes una rama `feature/*` si trabajas por ramas
y pega el prompt del paso correspondiente. Las tareas de cambios presentan un plan y esperan tu
aprobación antes de escribir; codebase-memory conserva su recorrido de indexación, sin plan de cambios propio.

El reporte incluye, en el mismo mensaje que la lista, el texto completo de cada prompt aplicable,
cada uno en su bloque de código; nombrar el workflow no basta. Los prompts aplicables son, en lista
cerrada, los de los ítems 2 a 5 cuyo condicional se cumple, y los dos de adoptar/refactorizar de su
stack cuando el proyecto tiene código, marcados como opcionales. El ítem 1 (`preparar-proyecto.sh`)
es una orden para el usuario, no un prompt. En el ítem 4 entrega solo la variante que corresponde.
Los `[…]` y `<…>` de las plantillas de esta guía son instrucciones para ti: sustitúyelos, corchetes y
signos angulares incluidos, por los datos reales obtenidos en la preparación; el texto final no contiene
`[`, `]`, `<` ni `>` de marcador. No inventes un dato que falte: si no salió de la preparación, no
entregues ese prompt, di qué dato falta y cómo obtenerlo.

1. El usuario ejecuta `cd "<PROYECTO>" && bash .agents/scripts/preparar-proyecto.sh`, revisa y hace commit; la IA no lo ejecuta en esta guía:
   `chore: preparar el proyecto para .agents`. Los workflows requieren Git con árbol limpio: si falta
   repositorio o primer commit, lo prepara el usuario, nunca tú. Explica lo pendiente según `cd "<PROYECTO>" && git status --short`.
2. Si las versiones elegidas difieren del código detectado, ejecutar `.agents/workflows/change-version.md`
   (back, front y SQL según corresponda) antes de los workflows generales; o que el usuario ajuste `stack.yaml`.
   `change-version` carga su propia documentación: su entrada no bloquea por documentación faltante del catálogo.
   El prompt identifica las tecnologías cuyas versiones de `stack.yaml` difieren del código, con
   «detectada → elegida». El workflow propone BOM, trenes y plugins y el usuario los aprueba; el prompt
   no fija sus versiones.
   Prompt: «Sigue `.agents/workflows/change-version.md` para alinear el código con las versiones de
   `stack.yaml` que difieren [tecnología: detectada → elegida] en [servicios o rutas reales]. No edites
   `stack.yaml`; si hiciera falta cambiarlo, dilo y espera al usuario. El workflow propone BOM, trenes y
   plugins y yo los apruebo. Presenta el plan y espera mi aprobación antes de escribir».
3. Si `herramientas.codebase_memory` es `true`, ejecutar `.agents/workflows/codebase-memory.md` para crear el grafo antes de `preparar-documentacion`; sin grafo, el cierre de `preparar-documentacion` bloquea con `GRAFO`.
   Prompt: «Sigue `.agents/workflows/codebase-memory.md` para crear o actualizar el grafo de este proyecto desde su raíz».
4. Ejecutar `.agents/workflows/preparar-documentacion.md` después del commit y, si aplica, del grafo:
   propone URL oficiales, las carga con aprobación y comprueba versión y citas; servicios con igual versión
   comparten documentación. Si avisa de una librería fuera de catálogo, usar allí «Ampliar el catálogo del
   proyecto», nunca editarlo a mano. Si aplica el paso 2, `change-version` ya carga y asocia la documentación
   de las versiones que cambia; `preparar-documentacion` se sigue ejecutando para el cotejo global,
   el preflight de cierre y para completar lo que falte, reutilizando lo cargado.
   Si aplica el paso 2 y `change-version` no terminó, ejecútalo primero.
   Si aplica el paso 2, prompt: «Sigue `.agents/workflows/preparar-documentacion.md` para completar la
   documentación que falte según su diagnóstico, con las versiones que tenga ahora el código; reutiliza lo ya
   cargado. Muéstrame las fuentes y su revisión y espera mi aprobación antes de cargarlas o asociarlas».
   Sin el paso 2, prompt: «Sigue `.agents/workflows/preparar-documentacion.md`
   para preparar la documentación de todas las tecnologías que detecte su diagnóstico,
   con las versiones que tiene ahora el código, incluidas, si las hay, las gestionadas
   por BOM y los trenes. Muéstrame las fuentes y su revisión y espera mi aprobación
   antes de cargarlas o asociarlas».
5. Resto según el caso:
   - Back sin servicios: leer `.agents/skills/service-creator/references/servicio-initializr.md` y dar los
     valores reales obtenidos con `cd "<PROYECTO>" && node .agents/scripts/stack.mjs get <clave>`, incluidas las coordenadas
     de dependencias ya filtradas. El usuario trae el servicio desde Initializr y lo pega en la raíz;
     después usa `.agents/workflows/incorporate-service.md`. Los siguientes puede pedirlos a la IA o traerlos del mismo modo.
   - Proyectos con código (back con servicios, front existente o SQL con objetos): presenta solo los dos prompts de su stack que figuran abajo; son opcionales y el usuario decide si los usa.
   - Front sin Next.js: el usuario crea el proyecto con la versión elegida y su gestor (por ejemplo,
     `create-next-app` de esa versión con TypeScript), instala las precondiciones de `.agents/workflows/bootstrap-project.md` y
     luego lanza ese workflow. No crees el proyecto ni instales nada durante esta guía.
   - Con gestión de usuarios: `.agents/workflows/add-user-management.md` en orden SQL → back → front; Clerk con registro
     restringido por invitación.
   - Back con `devops.infraestructura: jenkins-kubernetes`: si falta `devops/` o el archivo declarado
     en `devops.jenkinsfile`, ofrece generar el Jenkinsfile y los manifiestos mediante
     `.agents/workflows/implement-microservice-feature.md` y `devops-engineer` en modo generar, con plan
     aprobado para todos los servicios y el gateway y sus entornos. `DEVOPS_ESTADO` informa de lo pendiente;
     no autoriza escrituras. Nunca restaures `devops/` ni `devops/*/account/` desde el historial de git.
     Prompt: «Sigue `.agents/workflows/implement-microservice-feature.md` para generar [ruta declarada del Jenkinsfile]
     y los manifiestos que faltan para [lista real de servicios y gateway] con sus entornos declarados.
     Usa `devops-engineer` en modo generar, enumera cada artefacto en el plan y espera mi aprobación antes
     de escribir. Genera desde las plantillas; nunca restaures `devops/` ni `devops/*/account/` desde el historial de git».
     Remite además al usuario a `<KIT>/manual-usuario.md`, apartado «DevOps y Jenkins»:
     quitar shallow clone, crear
     credenciales con los IDs acordados, merge sin squash/rebase hacia promover e imagen nueva antes del
     primer despliegue de ese entorno. Tú no ejecutas Jenkins.

Prompt: adoptar (back)
```text
Quiero alinear con el .agents de la raíz de este proyecto estos servicios que ya existen, uno por uno, con .agents/workflows/incorporate-service.md y un plan aprobado para cada servicio:
- <ruta exacta del servicio 1>
- <ruta exacta del servicio 2>
Si el workflow no reconoce el servicio, detente y dímelo; no lo fuerces. No reorganices el código de negocio. Al terminar cada servicio, espera a que yo haga commit antes del siguiente.
```

Prompt: refactorizar (back)
```text
Quiero refactorizar estos servicios con .agents/workflows/implement-microservice-feature.md; compáralos con .agents/rules/architecture-rules.md:
- <ruta exacta del servicio 1>
- <ruta exacta del servicio 2>
Propón un plan sin cambiar el comportamiento y espera mi aprobación; si afecta varios servicios, presenta primero el plan maestro.
```

Prompt: adoptar (front)
```text
Quiero revisar con el .agents de la raíz de este proyecto estos módulos que ya existen: compara su configuración y núcleo con stack.yaml y las reglas; no ejecutes bootstrap-project sobre el proyecto existente:
- <ruta del módulo 1>
- <ruta del módulo 2>
No hay workflow de adopción general: presenta diferencias y propón qué peticiones lanzar después con implement-feature, sin escribir cambios; espera mi decisión.
```

Prompt: refactorizar (front)
```text
Quiero refactorizar estos módulos con .agents/workflows/implement-feature.md; compáralos con .agents/rules/architecture-rules.md:
- <ruta del módulo 1>
- <ruta del módulo 2>
Propón un plan para adaptar carpetas y capas sin cambiar el comportamiento y espera mi aprobación antes de escribir.
```

Prompt: adoptar (sql)
```text
Quiero revisar con el .agents de la raíz de este proyecto estos objetos que ya existen: compara sus notebooks permitidos con stack.yaml y .agents/rules/architecture-rules.md, excluyendo datos de prueba antes de abrirlos:
- <objeto y notebook 1>
- <objeto y notebook 2>
No hay workflow de adopción dedicado: presenta diferencias y un plan, sin persistir ni ejecutar SQL; espera mi decisión.
```

Prompt: refactorizar (sql)
```text
Quiero refactorizar estos objetos con .agents/workflows/build-database-feature.md; compáralos con .agents/rules/architecture-rules.md y excluye los datos de prueba antes de leer:
- <objeto y notebook 1>
- <objeto y notebook 2>
Propón un plan sin cambiar el comportamiento, las firmas ni el esquema y espera mi aprobación antes de aplicar cambios.
```

La explicación de claves queda en `.agents/config/claves.md`; revisa `.agents/rules/project.md` con secciones
«por completar» solo si su creación aparece en la salida. Para cambiar una clave después, sigue su ficha:
solo opciones y nomenclatura exigen regeneración por configuración; otras pueden requerir un workflow.
Por ejemplo, `documentacion.timeout_chat` se lee al usarlo; `backend.lombok` exige regenerar; Slack necesita un plan para `Jenkinsfile`.
El usuario regenera con `cd "<PROYECTO>" && python3 -I -B .agents/actualizar.py --kit <KIT>` y relanza el workflow.
La tarea pregunta sí/no/para revisión por diferencias: sí propone corregir en su plan; no conserva
la diferencia recordada en una línea; para revisión la recuerda ofreciendo aplicarla. Se guarda por valor
y servicio en `docs/decisiones-stack.md`, según el glosario; la comprobación previa solo informa.
En SQL algunos workflows consultan `SELECT VERSION()` antes del preflight; esta guía no consulta la base.
Para cambiar versiones después, usa `.agents/workflows/change-version.md` en los tres stacks; en back alinea versiones
compartidas entre servicios. Ese workflow prepara documentación de destino y cierra con los pendientes
para el usuario, incluido commit y preflight. No necesita `.agents/workflows/preparar-documentacion.md` por adelantado.

Al cerrar, remite al usuario al apartado «Trabajar con los workflows» de `<KIT>/manual-usuario.md`.
