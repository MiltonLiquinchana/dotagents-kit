# Enmienda del plan aprobado

Un plan aprobado solo cambia mediante una enmienda: un cambio acotado del plan que se presenta con su diff respecto al
aprobado y espera la aprobación literal del usuario. La abren los disparadores de abajo.

## Ámbito

La usa change-version. Las rutas completa y de corrección usan su propia enmienda acotada, definida en la Ruta Completa (sin rediseño;
el rediseño es el reinicio por `ARQUITECTURA`).

## Disparadores

- `CHANGES REQUIRED` con cualquier `tipo_rechazo`.
- `test-report.md` con `estado: fallo`.
- Un `bloqueado` cuya causa nombra un objeto o una celda, una dependencia o una versión fuera del plan aprobado.

Cada workflow puede añadir disparadores propios.

## Procedimiento

1. **Feedback.** Escribe `RUN_DIR/feedback.md` con los hallazgos de `review.md`, o la causa del `bloqueado` o de `test-report.md` con `estado: fallo`.
2. **Diseño.** Lanza `db-architect` según `.agents/workflows/references/ejecutar-fase.md`, con entradas
   `request.md`, `context.md`, `approved-plan.md`, el `technical-design.md` vigente (se lee antes de archivarlo),
   `feedback.md` y, si existe, `persist-report.md` y `test-report.md`. Su salida es un `technical-design.md` nuevo; el
   anterior pasa a `history/technical-design.<n>.md`. Cada workflow puede añadir fases de diseño.
3. **Plan.** El orquestador reescribe `RUN_DIR/plan-propuesto.md`, repite las comprobaciones previas a la aprobación
   que su workflow pide para las filas nuevas o cambiadas, lo valida con
   `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan` y lo presenta con su diff
   respecto al aprobado; espera la aprobación literal del usuario.
4. **Aprobación.** El plan anterior pasa a `history/approved-plan.<n>.md`; el nuevo `approved-plan.md` lleva un bloque
   `aprobacion`/`fecha` nuevo. `feedback.md` pasa a `history/feedback.enmienda-<n>.md`. Añade a la tabla de fases del
   manifest esta fila, con sus mismas columnas:
   `| enmienda <n> | workflow | request.md, context.md, feedback.md | technical-design.md, approved-plan.md | ok | — | — |`.
   `<n>` es el número de enmienda.
5. **Alcance.** Una enmienda solo añade o ajusta objetos o celdas; si exige retirar uno ya persistido, detente e informa.
6. **Topes.** Hay 2 enmiendas por RUN; con la tercera, detente.
7. **Reentrada.** La define cada workflow.
