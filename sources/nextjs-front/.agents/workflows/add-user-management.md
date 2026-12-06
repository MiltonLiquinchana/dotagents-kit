---
description: Instala pantallas de perfiles desde el contrato del backend, con las capas y autenticación del proyecto.
---
<!-- si-archivo integraciones.gestion_usuarios=organizaciones|aplicacion -->

# Añadir gestión de usuarios al front

1. Ejecuta `bash .agents/scripts/preflight.sh --workflow add-user-management --fase entrada`; si bloquea, detente. Crea RUN_DIR fuera de `.agents/` con `manifest.md` y la tabla de fases de `.agents/workflows/references/ejecutar-fase.md`. Pide la ruta del contrato del back; no leas otros repositorios. Sin contrato, el diseño propone nombres recomendados y registra el supuesto en el plan.
2. Escribe `RUN_DIR/request.md` con la solicitud literal del usuario. Invoca `context-analyzer` con `request.md`; su salida es `RUN_DIR/context.md`. Diseño con `api-integration-architect` en modo contratos, con `request.md` y `context.md`; su salida es `RUN_DIR/data-contracts.md` y con ella redactas `RUN_DIR/plan-propuesto.md`. `frontend-developer` actúa solo tras la aprobación. El diseño define endpoints, campos mínimos, nombres de las capas según nomenclatura, rutas y menú. **El plan advierte que Clerk debe tener registro restringido, solo invitados; sin roles, cualquier usuario con sesión puede administrar. La página de registro solo acepta invitaciones; pre-registro crea un perfil pendiente local y no pasa por Clerk.** No implementes roles. Incluye los archivos del núcleo/auth que falten y el contrato de API; pide aprobación antes de escribir.
3. Si falta el núcleo, ejecuta `bootstrap-project.md` con su plan aprobado. La fase de integración instancia sus assets de gestión mediante `node .agents/scripts/render-perfiles.mjs --output RUN_DIR/propuesta --prefijo-api <prefijo-del-contrato>`; si existen archivos, revisa su diff y no los sobrescribas sin estar listados en el plan. Las fases de integración y UI entregan code-changes*.md desde la propuesta; solo `file-writer` aplica el código de producción a los archivos aprobados. La fase de pruebas escribe los tests en __tests__/. La propuesta de UI integra provider, páginas y formularios a partir de sus assets, conserva el layout del proyecto y añade `/perfiles` al menú del proyecto aprobado. El pre-registro solo publica su DTO mínimo; verifica sus matchers en proxy. Quita cabeceras del generador al sembrar código editable. No edites stack.yaml.
4. Genera diff.patch con archivos nuevos (`git add -N` + `git diff HEAD`). Pruebas con `test-engineer`: `npx --no-install tsc --noEmit` y vitest de repositorio, servicio, controlador y flujo de perfiles. Comprueba las páginas de acceso/registro, proxy con pre-registro y envío de token en la rama activa, sin Clerk real. No instales nada sin permiso. Usa las pruebas de los assets, no resultados supuestos. Un fallo sigue «Según el veredicto»; sin ok no avances.
5. Ejecuta el gate local como en `implement-feature.md` y revisión con `code-reviewer`; el resultado sigue «Según el veredicto». `bloqueado` sigue «Según el veredicto». Documenta con `tech-writer`, actualiza manifest y la sección front del contrato con rutas, nombres de variables y rama API. No modifiques contratos de error ni otros proyectos.
6. Entrega la ruta del contrato y los resultados literales. **Repite en la salida: Clerk en registro restringido; todos los usuarios con sesión pueden administrar; sign-up solo acepta invitaciones y pre-registro no pasa por Clerk.** Indica los riesgos del endpoint público y que INACTIVO no revoca sesiones. No hagas commits automáticos.

## Según el veredicto

1. `estado: bloqueado` o `BLOCKED (infraestructura)`, de cualquier fase o de la revisión: si es por infraestructura, aplica la regla de bloqueo de `ejecutar-fase.md`. Si la causa nombra un archivo, una dependencia o una versión fuera del plan aprobado, sigue «Enmienda del plan aprobado». En cualquier otro caso, detente e informa o pide el dato o permiso que falta.
2. `APPROVED` o `APPROVED WITH RECOMMENDATIONS`: continúa con la documentación.
3. `CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION`, o fallos de compilación o pruebas: vuelve a la fase productora que generó lo señalado, con `feedback.md` (error literal o hallazgos de `review.md`). La corrección del código la produce `frontend-developer` (la integración por `render-perfiles.mjs` no recibe feedback); las pruebas, `test-engineer`; un desajuste de escritura, `file-writer`. Si lo señalado es un defecto de lo que genera `render-perfiles.mjs` o de sus plantillas, detente e informa con los hallazgos: no se corrige en el RUN. Antes de volver, los artefactos de salida de la fase (`code-changes.md` en el caso de `frontend-developer`) pasan a `history/<nombre>.<n>.md`. Después repite escritura, pruebas, gate y revisión. Máximo dos iteraciones por RUN, con un contador único que una enmienda no reinicia; con la tercera, detente. Para `fallo` de una fase se mantiene el máximo de dos intentos.
4. `CHANGES REQUIRED` con `tipo_rechazo: ARQUITECTURA`: sigue «Enmienda del plan aprobado».

## Enmienda del plan aprobado

1. Escribe `RUN_DIR/feedback.md` con los hallazgos de `review.md` o la causa del `bloqueado`.
2. Relanza `api-integration-architect` en modo contratos con sus mismas entradas más `feedback.md`; antes, `data-contracts.md` pasa a `history/data-contracts.<n>.md`. Nunca le pases `approved-plan.md`: cambiaría su modo. El plan aprobado lo compara el orquestador en el punto 3.
3. Reescribe `RUN_DIR/plan-propuesto.md`, valídalo con `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`, preséntalo con su diff respecto a `approved-plan.md` y espera la aprobación literal del usuario.
4. Aprobado: el plan anterior pasa a `history/approved-plan.<n>.md`; los `code-changes*.md` y `write-report.md` a `history/<nombre>.enmienda-<n>.md`; `feedback.md` a `history/feedback.enmienda-<n>.md`. Añade al manifest la fila `| enmienda <n> | workflow | feedback.md | data-contracts.md, approved-plan.md | ok | — | — |`.
5. La enmienda solo añade o ajusta archivos; si exige retirar uno ya escrito, detente. Máximo dos enmiendas por RUN; con la tercera, detente.
6. Reentrada: la integración del paso 3 (vuelve a ejecutar `render-perfiles.mjs` solo si la enmienda cambia lo que genera; antes, `RUN_DIR/propuesta` pasa a `history/propuesta.enmienda-<n>/`, porque el script no sobrescribe), `frontend-developer`, `file-writer` y lo que repite el punto 3 de «Según el veredicto».

Antes de aprobar cualquier plan, sigue `.agents/workflows/references/decisiones-stack.md`; consulta clases, remedios y códigos que resuelve este workflow en `.agents/config/codigos.yaml`.

Cualquier orden que escriba (cargas, `npm install`/`pnpm install`/`yarn install`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`; si falla o da `AVISO: viñeta ignorada`, corrige la lista según «Lista de archivos del plan» de `ejecutar-fase.md` y repítelo.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.
