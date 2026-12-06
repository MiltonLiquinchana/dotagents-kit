# Instrucciones para agentes

## Antes de empezar
Lee `.agents/stack.yaml` (parámetros del proyecto) y `.agents/rules/project.md` (descripción del
proyecto) al empezar la sesión; no los vuelvas a leer salvo que hayan cambiado (los escribió el usuario, un
script o una fase), que ya no estén en tu contexto (por ejemplo, tras una compactación) o que una regla del
workflow pida releerlos. Los marcadores `<clave>` que aparezcan en skills, reglas o workflows se resuelven con `stack.yaml`.

## Cómo trabajar
- Las skills están en `.agents/skills/<nombre>/SKILL.md`; esa ruta identifica el contenido de la skill cuando un workflow asigna una fase.
- Para inicializar un nuevo proyecto desde cero con la arquitectura base completa, ejecuta el workflow [.agents/workflows/bootstrap-project.md](.agents/workflows/bootstrap-project.md).
- Para implementar cualquier nueva funcionalidad o corrección en los componentes, sigue estrictamente [.agents/workflows/implement-feature.md](.agents/workflows/implement-feature.md).
- Todo cambio de código o de artefactos del proyecto (incluido adaptar pipeline, manifiestos o código tras cambiar `stack.yaml`) sigue un workflow. Si el usuario no lo nombra, el agente elige el que corresponde y lo dice antes de empezar; nunca aplica una skill suelta: `implement-microservice-feature` en el back, `implement-feature` en el front o `build-database-feature` en el SQL según el cambio, y los de versión, documentación e incorporación cuando proceda.
- En cualquier workflow, cada paso que asigna una skill se ejecuta en un agente nuevo, sin el historial de la sesión, y su fila en la tabla de fases de `manifest.md` registra `ejecución`. Solo el agente principal lee, una vez y antes del primer paso, `.agents/workflows/references/ejecutar-fase.md`; un agente lanzado así no lanza otros.
- Para generar o actualizar notas de conocimiento de ficheros sin implementar cambios de código, sigue [.agents/workflows/knowledge-base.md](.agents/workflows/knowledge-base.md).

## Reglas globales
- Todos los mensajes al usuario, también los breves entre herramientas, van en el idioma del usuario.
- **Criterio senior**: Decide con criterio de desarrollador frontend senior. No pidas permiso para decisiones técnicas cubiertas por las reglas.
- **Confirmación explícita**: Solicita confirmación solo en decisiones irreversibles: cambios de dependencias mayores, cambios de contrato público entre capas o eliminación de componentes reutilizables.
- **Secretos protegidos**: Ninguna tarea lee ni cita credenciales ni pasa archivos sensibles como contexto. Nunca escribas tokens en texto plano ni comandos. Está prohibido leer archivos de configuración para extraer un token, aunque no se imprima; solo los scripts de `.agents` pueden usarlo internamente. Si una credencial falla, detente e informa. Nunca pruebes otras credenciales, usuarios o servidores ni adivines contraseñas. Excepción: los datos de prueba que permite `.agents/rules/agent-browser.md`. Las rutas concretas de este proyecto están en `.agents/rules/project.md`.
- **Autenticación**: Si `integraciones.autenticacion` de `.agents/stack.yaml` no es `ninguna`, consulta la sección de autenticación de `.agents/rules/project.md` antes de tocar ese código y apóyate en la skill externa declarada ahí; si `herramientas.codebase_memory` de `.agents/stack.yaml` es `true`, actualiza el grafo con `python3 -I -B .agents/scripts/codebase-memory.py --indexar`.

## Herramientas de consulta
- **agent-browser**: Si `herramientas.agent_browser` de `.agents/stack.yaml` es `true`, verifica la feature en el navegador tras la prueba de humo. Detalle en `.agents/rules/agent-browser.md`.
- Las herramientas de SonarQube se llaman con `.agents/scripts/sonar-mcp.mjs`, no con el MCP directamente. El servidor MCP es propio del kit; URL y token solo por `SONARQUBE_URL` y `SONARQUBE_TOKEN`.
- **Codebase Memory**: Si `herramientas.codebase_memory` de `.agents/stack.yaml` es `true`, consulta el grafo (`search_graph`, `trace_path`, `get_code_snippet` y `get_file_outline`, con el proyecto resuelto por `python3 -I -B .agents/scripts/codebase-memory.py --resolver`) para comprender relaciones y arquitectura de código. Detalle en `.agents/rules/codebase-memory.md`.
- **tgrep**: Consulta notas de contexto e historial vinculante de correcciones previas en `knowledge-base/`. Detalle en `.agents/rules/tgrep.md`.

## Mapa de reglas
| Archivo | Qué contiene |
|---|---|
| `.agents/stack.yaml` | Parámetros del proyecto: nombre, stack, versiones, rutas y URLs que usan scripts, skills y workflows |
| `.agents/rules/project.md` | Descripción de este proyecto: qué es, decisiones propias, integraciones y archivos sensibles y protegidos |
| `.agents/rules/architecture-rules.md` | Reglas de Clean Architecture, TypeScript, calidad y aislamiento de re-renders |
| `.agents/rules/performance-budget.md` | Presupuesto y métricas de rendimiento frontend (LCP, TBT, bundle) |
| `.agents/rules/sonarqube-gate.md` | Reglas del gate de SonarQube y del análisis estático local |
| `.agents/rules/agent-browser.md` | Verificación de la app local en el navegador, aislamiento, evidencia y criterios de resultado |
| `.agents/rules/codebase-memory.md` | Guía de uso y reglas del grafo de conocimiento de código |
| `.agents/rules/knowledge-base.md` | Estructura, trazabilidad y mantenimiento de notas en `knowledge-base/` |
| `.agents/rules/tgrep.md` | Búsqueda y consulta de historial de decisiones y correcciones con tgrep |

## Documentación por versión

Open Notebook es obligatorio. El preflight comprueba su conexión y la existencia de los IDs asociados por GET, y coteja el inventario con `.agents/documentacion.json`. Prepara fuentes con aprobación en `.agents/workflows/preparar-documentacion.md`. `documentacion.json`, su Markdown y el catálogo del proyecto los escribe solo `documentacion.py`; nunca los edites a mano ni con código propio. Las órdenes con `--confirmar` o `--sha256-aprobado` solo se ejecutan dentro de `preparar-documentacion` (o `change-version`, si lo resuelve), tras la aprobación explícita del usuario de esa fuente y ese hash. Fuera de esos workflows, un «lanza preparar-documentacion» del preflight se propone al usuario, no se ejecuta. El catálogo del proyecto (`.agents/catalogo-proyecto.json`) lo amplía el script con la sección "Ampliar el catálogo del proyecto" de `preparar-documentacion.md`; el generador no lo sobrescribe. Consulta `python3 -I -B .agents/scripts/documentacion.py preguntar TECNOLOGIA "PREGUNTA_GENERICA" --servicio NOMBRE` (raíz: `.`). Solo preguntas públicas genéricas, sin código, tablas, datos, rutas ni credenciales. Solo las citas verificadas pueden entrar en un plan; sin evidencia pregunta al usuario. No cambies sus modelos ni su protección de Open Notebook.

No leas enteros los scripts del kit (`preflight.py`, `documentacion.py`…); usa `--help`, la salida de la orden o busca la función concreta que necesitas.

Si faltan fuentes del catálogo, se pueden añadir patrones a una tecnología existente o aportar una URL pública concreta o un archivo público externo al repositorio, según la sección «Fuentes aportadas por el usuario» de preparar-documentacion.md, preparando primero el notebook de la tecnología y versión. Requiere revisión de contenido, versión, privacidad y aprobación de propuesta.aprobacion_sha256, el hash de bytes de la fuente. El script decide oficialidad mediante dominios_oficiales del catálogo (host y ruta); una tecnología nueva puede proponer esas reglas al ampliar el catálogo. Registra origen, oficialidad y hashes; «no oficial» significa procedencia del fabricante/proyecto no acreditada y requiere aviso y aprobación, sin rechazo automático. No se cargan archivos internos, credenciales ni datos del proyecto. El cotejo sigue siendo local y los registros antiguos se leen sin reescribirlos.
<!-- si integraciones.autenticacion=clerk -->
Para incorporar Clerk después de inicializar la aplicación, ejecuta `.agents/workflows/add-authentication.md`: primero inventario y plan aprobado; regenerar por sí solo no modifica el código existente.
<!-- fin -->

## Bloqueos y alcance del preflight

Ante un bloqueo del preflight, conserva y muestra la salida literal y su remedio. Lee entera la salida de consola, sin recortarla con `head`, `tail` ni filtros. Lee `.agents/.cache/preflight-<workflow>-<fase>.txt` solo para consultar el detalle de un aviso agrupado cuyo código pertenezca al alcance de este workflow. La opción `--salida-completa` permite obtener toda la salida en consola. Antes de `RESUMEN`, las líneas `REPASO bloqueo i/N` (o, si no las hay, la línea `RESULTADO` anterior) listan todos los bloqueos con su remedio. Consulta `.agents/config/codigos.yaml` para el workflow y la fase de la invocación. El agente solo aplica un remedio si ese código pertenece al alcance de su workflow y el remedio está incluido en el plan aprobado. En otro caso se detiene; no modifica scripts de `.agents` ni código del proyecto para conseguir que pase el preflight. Un aviso o una parte del plan no autoriza escrituras: presenta su alcance y espera la aprobación del plan. Nunca edites `.agents/stack.yaml` ni regeneres tus instrucciones durante el workflow: lo hace el usuario. La única excepción previa al plan es PREPARACION: cualquier workflow puede proponer `bash .agents/scripts/preparar-proyecto.sh`; solo lo ejecuta con permiso del usuario. El commit `chore: preparar el proyecto para .agents` lo hace el usuario, o el agente únicamente con su permiso. Después repite el preflight con los mismos argumentos. Si quedan otros bloqueos, se aplica esta misma regla.
