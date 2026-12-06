---
description: Instala pantallas de perfiles desde el contrato del backend, con las capas y autenticación del proyecto.
---
<!-- si-archivo integraciones.gestion_usuarios=organizaciones|aplicacion -->

# Añadir gestión de usuarios al front

1. Ejecuta `bash .agents/scripts/preflight.sh --workflow add-user-management --fase entrada`; si bloquea, detente. Crea RUN_DIR fuera de `.agents/` con `manifest.md` y la tabla de fases de `.agents/workflows/references/ejecutar-fase.md`. Pide la ruta del contrato del back; no leas otros repositorios. Sin contrato, el diseño propone nombres recomendados y registra el supuesto en el plan.
2. Diseño con `api-integration-architect` y `frontend-developer`: define endpoints, campos mínimos, nombres de las capas según nomenclatura, rutas y menú. **El plan advierte que Clerk debe tener registro restringido, solo invitados; sin roles, cualquier usuario con sesión puede administrar. La página de registro solo acepta invitaciones; pre-registro crea un perfil pendiente local y no pasa por Clerk.** No implementes roles. Incluye los archivos del núcleo/auth que falten y el contrato de API; pide aprobación antes de escribir.
3. Si falta el núcleo, ejecuta `bootstrap-project.md` con su plan aprobado. La fase de integración instancia sus assets de gestión mediante `node .agents/scripts/render-perfiles.mjs --output RUN_DIR/propuesta --prefijo-api <prefijo-del-contrato>`; si existen archivos, revisa su diff y no los sobrescribas sin estar listados en el plan. Las fases de integración y UI entregan code-changes*.md desde la propuesta; solo `file-writer` aplica el código de producción a los archivos aprobados. La fase de pruebas escribe los tests en __tests__/. La propuesta de UI integra provider, páginas y formularios a partir de sus assets, conserva el layout del proyecto y añade `/perfiles` al menú del proyecto aprobado. El pre-registro solo publica su DTO mínimo; verifica sus matchers en proxy. Quita cabeceras del generador al sembrar código editable. No edites stack.yaml.
4. Genera diff.patch con archivos nuevos (`git add -N` + `git diff HEAD`). Pruebas con `test-engineer`: `npx --no-install tsc --noEmit` y vitest de repositorio, servicio, controlador y flujo de perfiles. Comprueba las páginas de acceso/registro, proxy con pre-registro y envío de token en la rama activa, sin Clerk real. No instales nada sin permiso. Usa las pruebas de los assets, no resultados supuestos. Fallo vuelve a la fase que lo produjo con feedback, máximo dos iteraciones; sin ok no avances.
5. Ejecuta el gate local como en `implement-feature.md` y revisión con `code-reviewer`; si fallan vuelve a implementación, después repite pruebas/gate/revisión. Con bloqueado detente y pide el dato o permiso faltante. Documenta con `tech-writer`, actualiza manifest y la sección front del contrato con rutas, nombres de variables y rama API. No modifiques contratos de error ni otros proyectos.
6. Entrega la ruta del contrato y los resultados literales. **Repite en la salida: Clerk en registro restringido; todos los usuarios con sesión pueden administrar; sign-up solo acepta invitaciones y pre-registro no pasa por Clerk.** Indica los riesgos del endpoint público y que INACTIVO no revoca sesiones. No hagas commits automáticos.

Antes de aprobar cualquier plan, sigue `.agents/workflows/references/decisiones-stack.md`; consulta clases, remedios y códigos que resuelve este workflow en `.agents/config/codigos.yaml`.

Cualquier orden que escriba (cargas, `npm install`/`pnpm install`/`yarn install`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`; si falla o da `AVISO: viñeta ignorada`, corrige la lista según «Lista de archivos del plan» de `ejecutar-fase.md` y repítelo.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.
