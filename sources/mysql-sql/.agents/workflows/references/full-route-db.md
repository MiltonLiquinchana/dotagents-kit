# Ruta Completa (Base de Datos)

Cargado solo cuando el orquestador determinó Ruta Completa. El Paso 0 ya se ejecutó en el orquestador y `RUN_DIR` está inicializado.

## Paso 1 — Análisis de contexto

- **Skill**: `sql-context-analyzer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/request.md`
- **Salida esperada**: `RUN_DIR/context.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → Paso 2.
  - `estado: fallo` | `bloqueado` → detener e informar al usuario.

## Paso 2 — Diseño técnico

- **Skill**: `db-architect`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/request.md`, `RUN_DIR/context.md`
- **Salida esperada**: `RUN_DIR/technical-design.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → Paso 3.
  - `estado: fallo` | `bloqueado` → detener e informar al usuario.

## Paso 3 — Generar Plan de Implementación y esperar aprobación

El workflow integra los artefactos de diseño (`context.md` y `technical-design.md`) en un Plan estructurado que presenta al usuario:

- ¿Qué se quiere realizar?
- Objetos de BD involucrados (tablas, SPs, funciones, vistas, triggers)
- Reutilización de objetos existentes (vía MCP / tgrep)
- ¿Qué puede romperse?
- ¿Cómo se verifica que funcionó?
- ¿Genera o resuelve deuda técnica?
- DDL propuesto y SPs propuestos con pruebas propuestas
- Capacidades de la versión usadas: una línea breve junto a cada bloque de código final, con qué aprovecha y desde qué versión existe.
- Justificación de decisiones

Los contratos, las firmas y los bloques de código del artefacto de diseño (`technical-design.md`) **no se resumen**: el plan los cita por el nombre del artefacto (por ejemplo, "contratos: los de `technical-design.md`, sin cambios"). Si el plan cambia algo respecto al artefacto, lo copia entero en el plan y dice qué cambió.

Al aprobarse el plan, ese artefacto queda congelado con él: si después cambia, se archiva en `history/` como el plan (ver la enmienda del plan aprobado, más abajo).

El plan incluye literalmente estas secciones; cada ruta parte de la raíz del repositorio, igual que en `git status`:

```markdown
## Archivos a crear o modificar
Una viñeta por ruta, sin subencabezados ni tablas dentro de la sección.
- `ruta/desde/la/raíz/del/repo.ext` — crear | modificar | borrar: motivo
- `origen.ext` → `destino.ext` — renombrar: motivo
- `git rm --cached` de `ruta.ext` — retirar del índice conservando en disco: motivo

## Pruebas a crear o modificar
- `ruta/de/la/prueba.ext` — escenario que cubre
```

La primera sección lista los notebooks `.dbcnb` que se crean o modifican; los objetos de BD se mantienen en la lista de diseño.

Antes de presentar el plan para aprobación, guarda el borrador en `RUN_DIR/plan-propuesto.md` y ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`. Con exit 2, completa la sección y repite la comprobación antes de presentarlo; con otro error, detente e informa con la salida literal. Si da `AVISO: viñeta ignorada`, corrige esa viñeta. Repite esta validación tras cualquier ajuste del plan antes de volver a pedir aprobación.

```text
⏸️ ESPERANDO APROBACIÓN — Responde "aprobado" para continuar o indica los cambios necesarios.
```

- **Enmienda del plan aprobado**: si una fase posterior descubre que el plan no se puede cumplir tal cual (falta una dependencia, una regla que el plan no contempló o un contrato que no encaja):
  - la fase devuelve `bloqueado` con la causa;
  - el orquestador propone el cambio acotado, con un diff del plan, y espera la aprobación literal del usuario;
  - el plan anterior pasa a `history/approved-plan.<n>.md` y, con él, los artefactos de diseño congelados que cambien;
  - se añade una fila al manifest con `enmienda <n>`;
  - la enmienda no consume iteraciones de corrección. Tope: 2 enmiendas por feature; con la tercera, se para y se propone reiniciar desde el diseño.
  - al aprobarse, los `code-changes*.md`, `write-report.md` y la salida de la fase bloqueada del intento pasan a `history/<nombre>.enmienda-<n>.md`; la ruta se reanuda en el Paso 4 (auditoría del script del plan enmendado) y el Paso 5a con el plan nuevo y `feedback.md` con la causa, y repite después todas las comprobaciones.
- **Si el usuario indica cambios**: para cambios de redacción/formato, ajusta el Plan directamente; para cambios técnicos, reinvoca `sql-context-analyzer` si cambia el contexto y luego `db-architect` con `RUN_DIR/feedback.md`. Aplica condiciones, vuelve a presentar el Plan actualizado y espera confirmación explícita en cada vuelta. Estos ajustes no consumen iteraciones y no tienen tope automático.
- **Si el usuario aprueba**: forma `RUN_DIR/approved-plan.md` con el bloque de aprobación vigente (texto literal del usuario y fecha), seguido del cuerpo de `RUN_DIR/plan-propuesto.md` sin cambios; manifest.md registra el seguimiento y no sustituye al campo de aprobación.
  El bloque de aprobación conserva la forma requerida por los consumidores; para una operación destructiva, el texto literal debe nombrarla. Después del bloque se copia el cuerpo del plan sin cambios:
  ```markdown
  ---
  aprobacion: "<texto literal del usuario>"
  fecha: <ISO-8601>
  ---
  <cuerpo íntegro de RUN_DIR/plan-propuesto.md, sin cambios>
  ```
  Avanza al Paso 4.

## Paso 4 — Auditoría de diseño

- **Skill**: `sql-code-reviewer` (modo `diseno`)
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`
- **Salida esperada**: `RUN_DIR/review.md`
- **Condición**: siempre
- **Según el resultado**:
  - `veredicto: APPROVED` o `APPROVED WITH RECOMMENDATIONS` → Paso 5a.
  - `veredicto: CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION`:
    - Escribir `RUN_DIR/feedback.md` y volver al Paso 3 para ajustar el plan.
  - `veredicto: CHANGES REQUIRED` con `tipo_rechazo: ARQUITECTURA`:
    - Pausa de confirmación con el usuario antes de reiniciar desde el Paso 1. Antes de limpiar, consulta los `execution-report.md` del intento actual y de `history/`: restaurar los archivos con git no revierte el DDL ya ejecutado en la BD viva. Informa los objetos ejecutados y espera instrucciones del usuario antes de reiniciar. Si hay cambios previos del usuario en el notebook, muéstrale la celda rechazada y pide confirmación antes de eliminar solo esa celda; elimina notebooks nuevos con `git clean -fd <ruta>` y restaura los modificados con `git checkout -- <ruta>` solo cuando no haya cambios previos que preservar. Si confirma y no queda ninguna instrucción pendiente sobre la BD, mueve `RUN_DIR` a `history/attempt-<n>/` y reinicia desde el Paso 1 (consume 1 reinicio).
  - `estado: bloqueado` o `fallo` de la revisión (o `BLOCKED (infraestructura)`): si la causa es de infraestructura, aplica la regla de bloqueo de `ejecutar-fase.md`; si falta un artefacto de entrada, genéralo y repite la revisión una vez; en otro caso, detener e informar al usuario.

## Paso 5a — Persistir en el notebook

- **Skill**: `sql-writer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/technical-design.md`, `RUN_DIR/review.md`
- **Salida esperada**: `RUN_DIR/persist-report.md`
- **Condición**: requiere `review.md` con `veredicto: APPROVED` o `APPROVED WITH RECOMMENDATIONS`
- **Según el resultado**:
  - `estado: ok` → el workflow compara el plan con el working tree con `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md`: si falta alguno o sobra alguno no declarado (exit 1), detiene el workflow e informa; un archivo extra solo vale si una enmienda lo añadió, en cuyo caso re-ejecuta el script con el plan ya enmendado. Con exit 2 o mayor, detiene el workflow e informa con la salida literal. Solo con exit 0 genera `RUN_DIR/diff.patch` con `git add -N -- <notebooks tocados>` y `git diff HEAD`, y avanza al Paso 5a.5.
  - `estado: fallo` | `bloqueado` → detener e informar al usuario.

## Paso 5a.5 — Gate determinista y sandbox

El workflow ejecuta directamente las herramientas deterministas y captura la salida:
```bash
python3 -B -E .agents/scripts/touched-objects.py --compact
python3 -B -E .agents/scripts/sql-lint.py
python3 -B -E .agents/scripts/sql-sandbox.py run --base HEAD
```
El workflow escribe `RUN_DIR/gate-report.md` con el resultado y códigos de salida. Un exit 2 con `BLOCKED (infraestructura)` sigue la regla de infraestructura de `ejecutar-fase.md` y no consume iteración; con `ERROR de uso`, corrige el comando y repítelo.
- **Según el resultado**:
  - Si linter y sandbox terminan sin errores nuevos → Paso 5b.
  - Si hay hallazgos o fallos nuevos:
    - Escribir `RUN_DIR/feedback.md` con el reporte del gate.
    - Volver al Paso 3 (consume 1 iteración): `sql-writer` no cambia el SQL, así que el orquestador corrige el script del plan con `feedback.md`, presenta su diff y espera la aprobación literal; después Paso 4 y Paso 5a, donde `sql-writer` reemplaza la celda. Si requiere cambiar el diseño, vuelve al Paso 2.

## Paso 5b — Ejecutar en la BD viva

- **Skill**: `sql-developer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/technical-design.md`, `RUN_DIR/review.md`, `RUN_DIR/persist-report.md`, `RUN_DIR/gate-report.md`, `conexión: <conexión>`
- **Salida esperada**: `RUN_DIR/execution-report.md`
- **Condición**: siempre tras pasar el gate determinista
- **Según el resultado**:
  - `estado: ok` → Paso 6.
  - `estado: fallo`:
    - Detener e informar al usuario el estado parcial de la BD devuelto por `execution-report.md`. No reintentar automáticamente sobre DDL.
  - `estado: bloqueado` → detener e informar al usuario.

## Paso 6 — Validar lógica

- **Skill**: `sql-test-engineer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/execution-report.md`, `conexión: <conexión>`
- **Salida esperada**: `RUN_DIR/test-report.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → Paso 7.
  - `estado: fallo`:
    - Escribir `RUN_DIR/feedback.md` con las correcciones requeridas de `test-report.md`.
    - Si el fallo está en la prueba, vuelve al Paso 6 con `feedback.md`, máximo dos intentos. Si es ajuste de script, vuelve al Paso 3 (consume 1 iteración): el orquestador corrige el script del plan, presenta su diff y espera la aprobación literal; después Paso 4 y Paso 5a. Si requiere rediseño, vuelve al Paso 2.
  - `estado: bloqueado` → detener e informar al usuario.

## Paso 7 — Optimizar rendimiento

- **Skill**: `performance-optimizer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/execution-report.md`, `RUN_DIR/test-report.md`, `conexión: <conexión>`
- **Salida esperada**: `RUN_DIR/performance-report.md`
- **Condición**: requiere `test-report.md` con `estado: ok`
- **Según el resultado**:
  - `estado: ok` → si no propone cambios o el plan ya es óptimo, Paso 8a. Si propone optimizaciones que el usuario desea aplicar, se incorporan al plan y se re-auditan (Paso 4).
  - `estado: bloqueado` → registrar causa y avanzar al Paso 8a.

## Paso 8a — Documentación técnica

- **Skill**: `sql-tech-writer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/diff.patch`
- **Salida esperada**: `RUN_DIR/docs-summary.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → Paso 8b.
  - `estado: fallo` | `bloqueado` → registrar advertencia y continuar al Paso 8b.

## Paso 8b — Documentación de objeto

- **Skill**: `sql-object-analyzer` (modo `creacion`)
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/persist-report.md`, `RUN_DIR/docs-summary.md`
- **Salida esperada**: `RUN_DIR/object-doc-report.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → actualizar `RUN_DIR/diff.patch` con `git add -N -- <notebooks tocados>` y `git diff HEAD` y avanzar al Paso 9.
  - `estado: fallo` | `bloqueado` → registrar advertencia y avanzar al Paso 9.

## Paso 9 — Actualizar Base de Conocimiento

- **Skill**: `knowledge-writer` (modo `escribir`)
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/diff.patch`, `tipo: feature`, `RUN_DIR/docs-summary.md` (si existe)
- **Salida esperada**: `RUN_DIR/knowledge-report.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → Paso 9.5.
  - `estado: fallo` → registrar advertencia y avanzar al Paso 9.5.

## Paso 9.5 — Verificar vinculación de Base de Conocimiento

- **Skill**: `knowledge-writer` (modo `verificar`)
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/knowledge-report.md`
- **Salida esperada**: `RUN_DIR/link-check.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → Paso 10.
  - `estado: fallo` | `bloqueado` → bloquear el commit; invocar una vez `knowledge-writer` en `modo: escribir`, con `approved-plan.md`, `diff.patch` y `feedback.md` (las notas con `estado_vinculacion: pendiente` y su causa), para que corrija su frontmatter; después repetir la verificación una sola vez. Si vuelve a fallar, detener e informar al usuario con las notas pendientes.

## Paso 10 — Confirmar cambios atómicamente en Git

El workflow ejecuta:
```bash
git status --porcelain
git add -- <rutas explícitas>
git commit -m "feat: <descripcion-de-la-feature>"
```
La lista de rutas es la unión de `## Archivos tocados` de todas las salidas del intento aprobado, las notas listadas en `knowledge-report.md` y los archivos que escribió el propio orquestador (por ejemplo, `docs/decisiones-stack.md`). Normalízala antes de usarla: cada notebook va con su carpeta (`<base_de_datos.carpeta_notebooks>/<notebook>.dbcnb`), todas las rutas son relativas a la raíz y se quita lo que está dentro de `RUN_DIR` o de `.agent-runs/`, que no se versiona. Antes de añadir, compara `git status --porcelain` con esa lista; si queda cualquier archivo modificado o sin seguimiento fuera de ella, detente e informa al usuario sin añadirlo ni descartarlo. Si el commit falla, detén e informa al usuario.

## Paso 10.5 — Actualizar el grafo (solo si herramientas.codebase_memory es true)

El workflow ejecuta:
Solo si `herramientas.codebase_memory` es `true`, ejecuta `python3 -I -B .agents/scripts/codebase-memory.py --indexar`; con `false`, registra el paso como omitido en `manifest.md`.

```bash
if [ "$(python3 -B -E .agents/scripts/stack.py get herramientas.codebase_memory)" = true ]; then
  python3 -I -B .agents/scripts/codebase-memory.py --indexar > "$RUN_DIR/graph-status.md" 2>&1
else
  printf '%s\n' 'OMITIDO: herramientas.codebase_memory=false' > "$RUN_DIR/graph-status.md"
fi
```
Genera `RUN_DIR/graph-status.md`.

Antes de aprobar o enmendar el plan, aplica `.agents/workflows/references/decisiones-stack.md`; incluye el registro entre los archivos aprobados si cambia.

Cualquier orden que escriba (cargas, `nb-edit.py`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.

`approved-plan.md` no se edita después de aprobarlo salvo con una enmienda aprobada. Si el comparador da «FALLO: faltan archivos declarados», «renombrado no aplicado», «retirada del índice no aplicada» o «falta ruta ignorada/excluida», o el preflight da `PLAN_ARCHIVOS`, sigue el remedio de `PLAN_ARCHIVOS` de `.agents/config/codigos.yaml`; cualquier otro fallo del comparador, detente y repórtalo.
