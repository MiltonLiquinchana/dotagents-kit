# Ejecución de fases

## Qué es una fase

Cada paso que asigna una skill se ejecuta en un **subagente nuevo**, sin el historial de la conversación. El orquestador (la sesión principal) solo prepara las entradas, lanza el subagente, valida la salida y decide el paso siguiente. Los pasos que son del propio workflow (preflight, aprobación del plan, `git`, grafo) los hace el orquestador.

## Contexto del orquestador

El orquestador coordina; no acumula en su contexto el trabajo pesado de las fases.

- **Salidas largas a archivo.** La salida de los scripts e inventarios del kit (`documentacion.py`, `servicios.py`, inventarios), de las herramientas de build y de SonarQube se guarda en un archivo de `RUN_DIR`, junto con su código de salida. El orquestador lee solo el resumen final, las líneas de bloqueo, aviso o plan, o los campos que necesita (`grep`, `python3 -c`, `jq`); no vuelca la salida entera. Guardar el archivo y el código de salida cumple las instrucciones de conservar la salida de los workflows («conserva su JSON», «Conserva JSON, Markdown y salidas literales», «Conserva comandos, exit y salidas»); «Conserva salida y exit» del paso 1 de `change-version` se refiere al preflight y queda fuera. Las órdenes de «## Comandos que pueden pedir permiso» se ejecutan tal cual, sin `sh -c`; redirigir su salida con `>` a un archivo de `RUN_DIR` está permitido y no cuenta como silenciarla. El preflight queda fuera de esta regla: sigue lo que dice el `AGENTS.md` del proyecto. El lote de cargas con `--confirmar` (`cargar-lote … --confirmar`) no lo ejecuta el orquestador. Lo lanza el usuario en su terminal, según `preparar-documentacion.md`. La validación sin `--confirmar` sí la ejecuta el orquestador. Después termina su turno y, al reanudar, lee solo el resultado.
- **`--help` solo de la suborden que va a usar**, por ejemplo `documentacion.py asociar --help`, nunca de todas.
- **Sin relecturas.** No vuelve a leer en la misma sesión un archivo que ya leyó, salvo que haya cambiado desde entonces (lo escribió una fase, un script o el usuario), que ya no esté en su contexto (por ejemplo, tras una compactación) o que una regla del workflow o de esta referencia pida releerlo (por ejemplo, el artefacto cuyo mensaje final no coincide con el frontmatter).
- **No lee las `SKILL.md` de las fases.** Para lanzarlas le basta su ruta en el mensaje fijo; si necesita validar algo concreto de una skill, busca solo esa línea.
- **`.agents/config/codigos.yaml`, solo por el código que necesita** (`grep -n '^  CODIGO:' .agents/config/codigos.yaml`), nunca entero.
- **No repite el diagnóstico de una fase.** Si una fase devuelve un problema que ya investigó, por ejemplo versiones divergentes con las salidas de `dependencyInsight` que guardó, el orquestador no vuelve a ejecutar ni a ampliar esas órdenes en su sesión: usa el artefacto de la fase (su informe y las salidas guardadas que cita). Si hace falta una enmienda, la fase que la propone recibe como entradas ese informe y esas salidas, según el mecanismo de enmiendas de cada workflow. Si falta una orden que el plan aprobado no autoriza, se incluye en la enmienda para que el usuario la apruebe; el orquestador no la ejecuta antes. No se crean skills ni fases nuevas, y no cambian los permisos. No afecta a las comprobaciones que el workflow asigna al orquestador (compilación, comparadores, cotejos): esas se ejecutan igual aunque una fase haya hecho algo parecido.
- **Espera sin vigilar.** Tras lanzar una fase, el orquestador espera su fin con la espera más larga que permita la
  herramienta y no consulta el estado de la fase entre esperas. Si la herramienta avisa sola cuando la fase termina,
  usa ese aviso; si lanzar la fase ya bloquea hasta su fin, no hay espera aparte. Ejemplo verificado: en Codex,
  `wait_agent` con `timeout_ms: 3600000`, sin `list_agents`; vuelve en cuanto la fase termina. Si la espera vuelve
  sin que la fase haya terminado, espera otra vez con el máximo. Tras dos esperas máximas seguidas sin fin, consulta
  el estado una sola vez; si sigue en curso, informa al usuario y espera su indicación, sin relanzar.

## Cómo se lanza

Usa la herramienta de la herramienta de IA que permita delegar una tarea en un agente nuevo:

- En Claude Code, la herramienta `Agent`.
- En OpenCode, la herramienta `subagent`.
- En Codex, la herramienta `spawn_agent` con `fork_turns: "none"`.

En otras herramientas (VS Code, Antigravity…) usa la equivalente si existe. No inventes nombres de herramientas: estos son los tres ejemplos verificados.

En Codex, `fork_turns: "none"` arranca el subagente sin heredar el historial del orquestador, que es justo lo que esta referencia exige. El valor por defecto (`fork_turns: all`) hereda la conversación entera, **incluidas las credenciales que el usuario haya escrito en ella**: no lo uses.

## Modelo del subagente

El techo es el modelo de la sesión (heredado): nunca se elige un modelo superior al de la sesión. Hay tres niveles:

- **Profundo:** el modelo de la sesión (heredado).
- **Estándar:** un modelo de programación de uso general de la misma herramienta, por debajo del de la sesión.
- **Ligero:** el modelo más económico de la misma herramienta que siga sirviendo para programar.

Si dos niveles darían el mismo modelo (por ejemplo, la sesión ya usa uno de nivel estándar, o la herramienta solo
ofrece uno por debajo), se funden: el nivel inferior usa el modelo del superior.

**Esfuerzo de razonamiento**, si la herramienta lo permite elegir: profundo, el de la sesión; estándar, medio;
ligero, bajo. Nunca por encima del de la sesión. Si la herramienta no lo permite, se omite.

**Cómo decide el orquestador.** Elige el nivel con lo que ya tiene en su contexto: el paso del workflow, la skill
de la fase, la lista de entradas que le va a pasar y, si existe, el plan aprobado. No abre ni lee archivos para
decidirlo. Después traduce el nivel a un modelo: solo valen identificadores que la herramienta ofrezca en su
esquema o en su contexto; nunca inventa uno. Si no hay ninguno que elegir, o el modelo del subagente viene de la
configuración de la herramienta y no se elige en cada llamada, usa el heredado y lo registra así.

**Barreras (precedencia, de mayor a menor).**

1. Profundo si la fase va a leer o editar configuración o credenciales: `application*`, `.env*`, `devops/`, cuentas
   o Secrets, archivos de build o de dependencias. El orquestador lo sabe por el paso del workflow o por la lista de
   archivos del plan aprobado. Ejecutar el build o los tests sin leer ni editar esos archivos no activa la barrera.
   Si no puede saberlo sin abrir nada, profundo.
2. Profundo para toda fase que diseña, planifica o revisa.
3. Ante la duda, el nivel superior.

| Nivel | Skills |
|---|---|
| Profundo | `spring-architect`, `microservices-architect`, `api-integration-architect`, `jpa-data-expert`, `code-reviewer`, `service-creator`, `profile-installer` |
<!-- si devops.infraestructura=jenkins-kubernetes -->
| Profundo | `devops-engineer`, en todos sus modos. |
<!-- fin -->
| Estándar | `backend-developer`, `qa-engineer`, `context-analyzer`, `tech-writer` |
| Ligero (solo bajo todas las condiciones) | `file-writer`, solo si el `code-changes*.md` aprobado no incluye configuración y la compilación y el comparador comprueban la salida. |
| Ligero (solo bajo todas las condiciones) | `knowledge-writer`, solo al persistir notas de contexto ya generado, sin configuración en entradas/código y con salida comprobada por el orquestador. |

La primera barrera manda sobre la tabla: una fase estándar o ligera que va a leer o editar configuración va con
profundo (por ejemplo, `tech-writer` cuando el paso le pide informar de la configuración de cada perfil).

**Escalado.** Si una fase estándar o ligera falla la validación de «## Validación del resultado» o una comprobación
por script del workflow (comparador, cotejo), se repite una vez un nivel más arriba, saltando los niveles que
compartan modelo, en una fila nueva con `iteración` +1. Este escalado no consume los intentos del workflow. Como
máximo hay un escalado de este tipo por fase y RUN; si vuelve a fallar, se sigue la regla del workflow.

Una salida que falta o un frontmatter inválido siguen la regla de cada workflow (detenerse), sin escalado. Un
rechazo de la revisión o un fallo de compilación siguen la ruta de corrección del workflow y consumen su iteración,
como hoy; en esa iteración, la fase que se relanza va un nivel más arriba que la vez anterior. No se escala por un
bloqueo de infraestructura ni por un `bloqueado` que pide un dato o una enmienda.

**Registro.** La columna `ejecución` del manifest lleva una de estas formas literales:

- `subagente (modelo: <nombre>, nivel: <nivel>)`, si el orquestador eligió el modelo (también en profundo, con el
  nombre del modelo de la sesión si lo conoce);
- `subagente (modelo: heredado, nivel: profundo)`, si eligió profundo sin conocer el nombre;
- `subagente (modelo: heredado)`, solo si la herramienta no deja elegir;
- `misma sesión`, como hoy.

Debajo de la tabla de fases, una línea por fase con el motivo del nivel en pocas palabras. El nombre del modelo no
puede contener paréntesis ni el carácter `|`: el preflight no acepta esa fila.

Un modelo ligero obedece peor las reglas, así que el ligero solo se usa donde un script comprueba la salida; el
estándar, para fases que escriben con plan aprobado o documentan y cuyo resultado revisa otra fase o un script. El
ahorro de tokens viene de ejecutar cada paso en un agente nuevo; el nivel solo abarata el token.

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
7. El workflow lo sigue el orquestador, no tú: no leas `.agents/workflows/`, salvo la sección que cite tu skill o una regla que leas, o un archivo de tu lista de entradas.
8. Tu SKILL.md, las reglas que cite, las referencias de su carpeta references/ que cite y tus archivos de entrada se leen completos; de un workflow, solo la sección que permite la regla 7. De cualquier otro archivo o salida de orden (JSON, inventarios, salidas de build) lee solo los campos o líneas que necesites (`python3 -c`, `jq`, `grep`), sea del tamaño que sea.
No envíes mensajes al orquestador durante la fase. Al terminar responde solo: "salida: <ruta> · estado: <ok|fallo|bloqueado>".
Relee tu salida antes de responder: el `estado` que anuncias es el del frontmatter del artefacto escrito.
```

## Validación del resultado

Al volver, el orquestador comprueba que el archivo existe y valida su cabecera (`estado`, `entradas_leidas`). El subagente declara qué ficheros de entrada leyó completos; si no leyó alguno, lo indica y la fase no acepta una salida que afirme lo contrario. En un reintento comprueba además que se usó `feedback.md`. Solo para la fase de revisión, un `review.md` sin la `SKILL.md` de su fase en `entradas_leidas` no cuenta.
El estado lo da el **frontmatter del artefacto escrito**, no el mensaje final del subagente. Si el mensaje final y el frontmatter no coinciden, el orquestador relee el artefacto: si está completo y es válido, sigue con el estado del frontmatter y lo anota en el manifest; si no, para e informa al usuario.
Al validar una fase, el orquestador **cierra su subagente** para que no quede activo consumiendo contexto. Ciérralo si la herramienta lo permite (en Codex, `close_agent`; `interrupt_agent` si sigue ejecutando); si no lo permite, comprueba con `list_agents` que terminó y anótalo en el manifest. Antes del `git commit`, comprueba que no queda ningún subagente activo.
En `manifest.md`, cada paso con skill deja una fila de la tabla de fases (`| paso | skill o "workflow" | entradas | salida | estado | ejecución | iteración |`). La columna `ejecución` lleva `subagente (modelo: <nombre>, nivel: <nivel>)`, si el orquestador eligió el modelo (también en profundo, con el nombre del modelo de la sesión si lo conoce); `subagente (modelo: heredado, nivel: profundo)`, si eligió profundo sin conocer el nombre; `subagente (modelo: heredado)`, solo si la herramienta no deja elegir; o `misma sesión`, solo según «## Sin subagentes (último recurso)». Debajo de la tabla, una línea por fase con el motivo del nivel en pocas palabras. Una fase sin `ejecución` no se valida. Un paso omitido lleva `estado` `omitido` y no necesita `ejecución`. Un reintento, un escalado de «## Modelo del subagente» o el relanzamiento de una fase bloqueada por infraestructura tras resolverla añade una fila con `iteración` +1; el relanzamiento por infraestructura no consume los intentos del workflow. Al cerrar su propio workflow, `incorporate-service` y `preparar-documentacion` ejecutan el preflight de cierre para comprobar la tabla de fases. En los demás workflows, el orquestador comprueba la tabla antes de cerrar. No anotes subagente si no lo lanzaste.

**Bloqueo por infraestructura.** Una fase está bloqueada por infraestructura cuando su artefacto tiene `estado: bloqueado` y la causa, buscada con `grep` en el campo `causa` o `veredicto` del frontmatter, si existe, o en la línea de causa del cuerpo, contiene `BLOCKED (infraestructura)` o uno de estos códigos: `HERRAMIENTA`, `OPEN_NOTEBOOK`, `GRAFO`, `TGREP`, `SONARQUBE`, `SONAR_MCP`, `SONAR_SERVIDOR`. Cualquier otro `bloqueado` (falta un dato, una entrada o un artefacto, o hace falta una enmienda) sigue la regla de su ruta.

En ese caso el orquestador detiene el workflow, informa al usuario con la causa literal y, si el código está en `.agents/config/codigos.yaml`, con su remedio; no diagnostica ni repara la infraestructura en su sesión, no lanza otra instancia de la fase y no aplica el «Escalado» de la sección de modelo. Cuando el usuario indique que lo resolvió, relanza la misma fase en una fila nueva del manifest con `iteración` +1.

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

En entornos con sandbox, estos comandos pueden pedir aprobación al usuario. Si la piden, se aprueba **comando a comando** y sin rodeos: no se envuelven en `sh -c`, no se sustituyen por alternativas ni se silencian. Redirigir su salida con `>` a un archivo de `RUN_DIR` está permitido y no cuenta como silenciarla.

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
