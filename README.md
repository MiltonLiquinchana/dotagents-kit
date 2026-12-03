# dotagents-kit

Instrucciones para que una IA de programación trabaje en tu proyecto siguiendo un proceso fijo:
diseñar, pedir tu aprobación, implementar, probar, pasar el quality gate, revisar y documentar.

`dotagents-kit` genera, dentro de tu proyecto, una carpeta `.agents/` con workflows, skills, reglas y
scripts adaptados a tu `stack.yaml`. Puede usarse con herramientas que lean `AGENTS.md`, como
opencode o codex. Claude Code carga `CLAUDE.md`: crea en tu proyecto ese archivo con la línea
`@AGENTS.md` para que incluya las instrucciones que genera el kit.

## Stacks

| Carpeta | Stack | Incluye |
|---|---|---|
| `sources/springboot-back` | Microservicios Spring Boot con Gradle | Persistencia JPA/JDBC, Lombok, gateway, autenticación con Clerk (opcional), Jenkins + Kubernetes (opcional), gestión de usuarios (Clerk, opcional) |
| `sources/nextjs-front` | Next.js (App Router) con TypeScript | Capas de API, notificaciones opcionales, llamadas a la API desde navegador o servidor, autenticación con Clerk (opcional), gestión de usuarios (Clerk, opcional) |
| `sources/mysql-sql` | MySQL con notebooks `.dbcnb` | Sandbox desechable, linter SQL, pruebas por objeto, gestión de usuarios (opcional) |

## Empezar

Requisitos: Git, Python 3, `jq`, `tgrep`, Open Notebook con un proveedor de modelos y una IA que pueda
ejecutar comandos y escribir archivos; según el stack, Node.js, `curl`, SonarQube y su servidor MCP
(back y front; el kit lo descarga en `~/.dotagentskit` con tu permiso), JDK (back) y Java ≥ 21 para ese MCP (back y front), PyYAML y
Docker/Podman (SQL), y `db-mcp-server` para los pasos con la base real (SQL).
Con `herramientas.codebase_memory: true` necesitas también la CLI [Codebase Memory](https://github.com/DeusData/codebase-memory-mcp); el índice es local y se crea una vez por cada copia del repositorio (clon o worktree).
Para el front, [agent-browser](https://github.com/vercel-labs/agent-browser) es opcional: se necesita con `herramientas.agent_browser: true`.
Consulta la [tabla de requisitos](manual-usuario.md#requisitos).

1. Clona este repositorio con `git clone <url>`; en la documentación esa ruta se llama `<KIT>`.
2. Abre tu IA en el workspace de **tu** proyecto y pídele que siga
   `<KIT>/guia-ia-preparar-proyecto.md`. La guía presenta un formulario HTML local con las fichas
   y lo detectado, valida tus respuestas y pregunta por chat solo lo pendiente. Si prefieres
   trabajar sin navegador, puedes responder todo por chat. Después revisas el stack.yaml y,
   con tu confirmación, la IA ejecuta el generador.
3. Sigue el orden de [Qué haces después de generar](manual-usuario.md#qué-haces-después-de-generar):
   prepara el proyecto, revisa y haz el commit indicado, ajusta las versiones y, si `herramientas.codebase_memory`
   es `true`, pide `codebase-memory` antes de `preparar-documentacion`: sin grafo, el cierre de
   `preparar-documentacion` bloquea. Después pide `preparar-documentacion`.
4. Elige una tarea del [catálogo de tu stack](manual-usuario.md#2-trabajar-con-los-workflows) y pídesela a la IA.

El [manual de usuario](manual-usuario.md) explica cada paso, el prompt exacto, los requisitos,
los catálogos de workflows y qué hacer cuando el preflight se detiene.

## Estructura

- `sources/<carpeta del stack>/`: las plantillas de cada stack. No son instrucciones para la IA de este repositorio.
- `guia-ia-preparar-proyecto.md`: la guía que sigue la IA en tu proyecto.
- `manual-usuario.md`: el manual para personas.
- `ejemplos/<carpeta del stack>/project.md`: un `project.md` completado para un proyecto ficticio.
- `checkers/`: validan las plantillas.
- `herramientas/`: formulario HTML autocontenido, su generador/validador Python y su código fuente React + TypeScript.

## Para contribuir

Ejecuta los seis `checkers/check-*.py` desde la raíz con
`python3 -I -B checkers/<checker>.py` (sustituye `<checker>` por el nombre sin `.py`).
`check-stack.py` necesita PyYAML en el Python del sistema, por ejemplo mediante el paquete
`python3-yaml`: con `-I` no se carga el site-packages del usuario.

El usuario abre el formulario compilado y usa Python 3 para generar y validar sus respuestas;
no necesita Node ni npm para ese formulario. Para recompilarlo como mantenedor necesitas
Node ≥24. Desde herramientas/formulario-app/ ejecuta `npm ci && npm run build` y versiona
herramientas/formulario.html junto al código y package-lock.json. Las dependencias tienen
versiones exactas. Comprueba la huella con `python3 -I -B checkers/check-formulario.py`;
no necesita Node. Mantén REGLAS_GUIA de herramientas/formulario.py junto con el paso 4 de la guía.

Desde la app, `npm run test:logica` prueba la lógica y la presentación; `npm run test:formulario`
ejecuta la paridad Python/TypeScript, el validador y la generación en proyectos de juguete.
`npm run test:referencias` comprueba cada cita de REGLAS_GUIA contra la guía vigente.
Las pruebas trabajan sobre copias temporales y no modifican las plantillas de sources/.

## Licencia

[MIT](LICENSE).
