# Ejecución de fases

## Qué es una fase

Cada paso que asigna una skill se ejecuta en un **subagente nuevo**, sin el historial de la conversación. El orquestador (la sesión principal) solo prepara las entradas, lanza el subagente, valida la salida y decide el paso siguiente. Los pasos que son del propio workflow (preflight, aprobación del plan, `git`, grafo) los hace el orquestador.

## Cómo se lanza

Usa la herramienta de la herramienta de IA que permita delegar una tarea en un agente nuevo:

- En Claude Code, la herramienta `Agent`.
- En OpenCode, la herramienta `subagent`.
- En Codex, la herramienta `spawn_agent` con `fork_turns: "none"`.

En otras herramientas (VS Code, Antigravity…) usa la equivalente si existe. No inventes nombres de herramientas: estos son los tres ejemplos verificados.

En Codex, `fork_turns: "none"` arranca el subagente sin heredar el historial del orquestador, que es justo lo que esta referencia exige. El valor por defecto (`fork_turns: all`) hereda la conversación entera, **incluidas las credenciales que el usuario haya escrito en ella**: no lo uses.

## Modelo del subagente

El techo es el modelo de la sesión (heredado). El orquestador nunca elige un modelo superior al de la sesión. Si la herramienta no permite elegir modelo, se usa el heredado y se registra así.

**Heredado** para toda skill que decide: analiza contexto, diseña o planifica, implementa código nuevo, escribe o diagnostica pruebas, revisa, genera DevOps o crea servicios o perfiles. También para toda fase cuyas entradas incluyan configuración: `application*`, `.env*`, `devops/`, build o dependencias.

**Ligero** (un modelo más ligero de la misma herramienta) solo si la fase ejecuta algo ya decidido y un script o el orquestador comprueba su salida:

- un escritor que aplica un `code-changes*.md` aprobado sin configuración (lo verifican la compilación y el comparador);
- el que persiste notas de conocimiento.

**Precedencia.** Si una fase cumple las dos condiciones, gana heredado. Ante la duda, heredado. Si la herramienta no deja elegir modelo, también heredado.

**Escalado.** Si la fase ligera falla la validación, se repite una vez con el heredado, en una fila nueva con `iteración` +1. Este escalado no consume los intentos que permite cada workflow.

Un modelo ligero obedece peor las reglas, así que solo se usa donde los scripts ponen las barreras. El ahorro de tokens viene de ejecutar cada paso en un agente nuevo; el modelo ligero solo abarata el token.

| Modelo | Skills |
|---|---|
| Heredado | `api-integration-architect`, `backend-developer`, `code-reviewer`, `context-analyzer`, `jpa-data-expert`, `microservices-architect`, `profile-installer`, `qa-engineer`, `service-creator`, `spring-architect`, `tech-writer` |
<!-- si devops.infraestructura=jenkins-kubernetes -->
| Heredado | `devops-engineer`, en todos sus modos. |
<!-- fin -->
| Ligero (solo bajo todas las condiciones) | `file-writer`, solo si el `code-changes*.md` aprobado no incluye configuración y la compilación y el comparador comprueban la salida. |
| Ligero (solo bajo todas las condiciones) | `knowledge-writer`, solo al persistir notas de contexto ya generado, sin configuración en entradas/código y con salida comprobada por el orquestador. |

## Mensaje fijo para el subagente

El orquestador rellena los marcadores antes de lanzar la fase:

```text
Eres la fase <paso> de un workflow. Trabaja solo con lo que se indica aquí.
1. Lee completo .agents/skills/<skill>/SKILL.md y las reglas que cite.
2. Lee solo estos archivos de entrada: <lista de rutas en RUN_DIR> (y modo: <modo>, si aplica).
3. Escribe tu salida en <OUT_DIR>/<artefacto>, con la cabecera que pide la skill.
4. No leas otros archivos de RUN_DIR ni escribas archivos del proyecto, salvo que tu skill lo pida.
5. No lances subagentes ni delegues en otra IA: haz tú todo el trabajo de la fase.
6. No leas enteros los scripts del kit (`preflight.py`, `documentacion.py`…); usa `--help`, la salida de la orden o busca la función concreta que necesitas.
Al terminar responde solo: "salida: <ruta> · estado: <ok|fallo|bloqueado>".
Relee tu salida antes de responder: el `estado` que anuncias es el del frontmatter del artefacto escrito.
```

## Validación del resultado

Al volver, el orquestador comprueba que el archivo existe y valida su cabecera (`estado`, `entradas_leidas`). El subagente declara qué ficheros de entrada leyó completos; si no leyó alguno, lo indica y la fase no acepta una salida que afirme lo contrario. En un reintento comprueba además que se usó `feedback.md`. Solo para la fase de revisión, un `review.md` sin la `SKILL.md` de su fase en `entradas_leidas` no cuenta.
El estado lo da el **frontmatter del artefacto escrito**, no el mensaje final del subagente. Si el mensaje final y el frontmatter no coinciden, el orquestador relee el artefacto: si está completo y es válido, sigue con el estado del frontmatter y lo anota en el manifest; si no, para e informa al usuario.
Al validar una fase, el orquestador **cierra su subagente** para que no quede activo consumiendo contexto. Ciérralo si la herramienta lo permite (en Codex, `close_agent`; `interrupt_agent` si sigue ejecutando); si no lo permite, comprueba con `list_agents` que terminó y anótalo en el manifest. Antes del `git commit`, comprueba que no queda ningún subagente activo.
En `manifest.md`, cada paso con skill deja una fila de la tabla de fases (`| paso | skill o "workflow" | entradas | salida | estado | ejecución | iteración |`). La columna `ejecución` lleva `subagente (modelo: <nombre>)`, si el orquestador eligió el modelo; `subagente (modelo: heredado)`, si la herramienta no permite elegir; o `misma sesión`, solo según «## Sin subagentes (último recurso)». Una fase sin `ejecución` no se valida. Un paso omitido lleva `estado` `omitido` y no necesita `ejecución`. Un reintento o un escalado (D) añade una fila con `iteración` +1. El preflight de cierre lo comprueba. No anotes subagente si no lo lanzaste.

## Lista de archivos del plan

`comparar-plan.py` solo lee las viñetas de las secciones de archivos. Redacta el plan para que la lista sea verificable:

- **Sección de archivos.** Su título contiene, en minúsculas, `archivo`, `objeto` o `afectados`.
- **Viñetas.** Cada viñeta lleva como primera cita entre comillas invertidas la ruta de **un archivo**, relativa a la raíz: con extensión (`src/Feature.java`, `application.yaml`) o uno de estos nombres: `Dockerfile`, `Jenkinsfile`, `Makefile`, `Containerfile`, `gradlew`, `.gitignore`, `.dockerignore`, `.cbmignore`, `.gitattributes`. Una carpeta (`devops/k8s/`), un comodín (`src/**/*.java`) o un archivo sin extensión que no esté en esa lista (`README`) no cuentan: la viñeta se ignora y `--solo-plan` la avisa con `AVISO: viñeta ignorada`. Lista cada archivo por separado.
- **Renombre.** `` `origen` → `destino` `` (o `->`). **Retirada del índice:** `git rm --cached` con la ruta.
- **Solo rutas que cambiarán.** Una ruta escrita en un párrafo no cuenta.
- **Secciones aparte.** `## Sin cambios` (o la actual `## Artefactos DevOps sin cambios`) y `## Archivos que se regeneran` van al mismo nivel que la sección de archivos o por encima; un encabezado más profundo queda dentro de ella y sigue siendo obligatorio. `## Sin cambios` no lleva en el título `archivo`, `objeto`, `afectados`, `prueba` ni `regenera`; `## Archivos que se regeneran` lleva `regenera`.
- **Títulos mixtos prohibidos.** El título de la sección de archivos nunca contiene `regenera` ni `prueba`: la volvería permitida entera y se perderían los «faltan».
- **URL y evidencia.** No van dentro de esas secciones. Si van, no llevan comillas invertidas, porque una URL así cuenta como ruta.

Ejemplo:

````markdown
## Archivos a crear o modificar
- `src/Feature.java` — crear.
- `docs/viejo.md` → `docs/nuevo.md` — renombrar.
## Sin cambios
- `devops/Jenkinsfile` — se verifica, no se escribe.
## Archivos que se regeneran
- `package-lock.json` — puede quedar idéntico.
````

## Sin subagentes (último recurso)

Si la herramienta no tiene ninguna forma de lanzar subagentes, la fase se ejecuta en la misma sesión con las mismas reglas: leer solo sus entradas, escribir solo su salida y anotar `misma sesión` en la columna `ejecución` de su fila. Nunca se elige este modo por comodidad.

## Comandos que pueden pedir permiso

En entornos con sandbox, estos comandos pueden pedir aprobación al usuario. Si la piden, se aprueba **comando a comando** y sin rodeos: no se envuelven en `sh -c`, no se sustituyen por alternativas ni se silencian.

- Escrituras en `.git/`: `git add`, `git commit` y `bash .agents/scripts/touched-files.sh`.
- `./gradlew`: puede pedir permiso por el lock de `~/.gradle`.
- La red: SonarQube (canario, gate, registro del proyecto y `node .agents/scripts/sonar-mcp.mjs`), la API en pruebas y tgrep cuando habla con su servidor.

## Contrato de escritura

| Qué se escribe | Quién escribe |
|---|---|
| Código de producción | Solo `file-writer`, a partir de los `code-changes*.md`. |
| Esqueleto de un servicio nuevo (plantillas de `service-creator`) | La fase de creación de servicio, solo los archivos que lista el plan. |
| Pruebas | La fase de pruebas, en `src/test/**` del servicio. |
| Documentación (Javadoc, `// WHY:` / `// NOTE:`, README) | Las skills de desarrollo, dentro de su `code-changes*.md`; `file-writer` lo aplica al working tree. |
<!-- si devops.infraestructura=jenkins-kubernetes -->
| Artefactos DevOps | La fase DevOps, solo en modo `generar` y solo los que lista el plan. |
<!-- fin -->
| Notas de `knowledge-base/` | La fase de conocimiento. |

Esto vale en los dos modos de ejecución.
