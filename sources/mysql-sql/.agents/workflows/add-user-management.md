---
description: Instala perfiles mínimos y entrega su contrato al backend mediante un plan aprobado y pruebas locales.
---
<!-- si-archivo integraciones.gestion_usuarios=organizaciones|aplicacion -->

# Añadir gestión de usuarios a la base

1. Primero resuelve el MCP mcp.base_de_datos y una conexión de conexiones en stack.yaml: una se usa, con dos o más pregunta al usuario cuál, ninguna no llama a la base real. Nunca uses otra conexión expuesta. Comprueba con SELECT VERSION() en solo lectura y extrae la primera coincidencia `\d+\.\d+\.\d+`; si falla la conexión declarada o falta la herramienta esperada, informa y detente. Si responde sin versión normalizable, avisa y omite el dato. Después ejecuta `bash .agents/scripts/preflight.sh --workflow add-user-management --fase entrada --dato version_real=<V>` sustituyendo <V> por la versión normalizada; sin conexión/dato ejecuta `bash .agents/scripts/preflight.sh --workflow add-user-management --fase entrada`. No guardes ni pases respuesta cruda. Si bloquea, detente. Crea RUN_DIR fuera de `.agents/`, con `manifest.md` y la tabla de fases de `.agents/workflows/references/ejecutar-fase.md`; no uses `/tmp` para artefactos del proyecto.
2. Escribe `RUN_DIR/request.md` con la solicitud literal del usuario. Invoca `sql-context-analyzer` con `request.md`; su salida es `RUN_DIR/context.md`. La fase de diseño (`db-architect`), con `request.md` y `context.md`, produce `RUN_DIR/technical-design.md`, con el que redactas `RUN_DIR/plan-propuesto.md`; fija el modelo de stack, nombres físicos según nomenclatura, los cuatro estados y los procedimientos del contrato. Si falta contrato, propone los nombres recomendados y declara ese supuesto. Lista todos los notebooks, objetos y pruebas a escribir; pide aprobación del plan antes de persistir.
<!-- si integraciones.gestion_usuarios=organizaciones -->
Pregunta si se usa tabla de organizaciones nueva o existente; para existente pide nombre, PK, columna Clerk y columna de nombre, sin consultar otro repositorio. Esa elección forma parte del plan aprobado.
<!-- fin -->
3. Ejecuta `profile-installer` con el plan aprobado y OUT_DIR. `bloqueado` sigue «Según el veredicto»; `profile-installer` no recibe feedback, así que con `fallo` detente e informa. Sin ok no avances.
4. La fase de revisión de diseño (`sql-code-reviewer`, modo `diseno`) recibe `approved-plan.md` y el SQL materializado (`OUT_DIR/sql`); el resultado sigue «Según el veredicto». Sin `APPROVED` no persistas. La fase de persistencia (`sql-writer`) recibe `approved-plan.md`, `review.md` y el SQL materializado, y usa `nb-edit.py upsert` para cada objeto en los notebooks de stack, sin editar YAML a mano. Añade la celda de semillas aprobada sin incluir datos personales. Los notebooks son archivos del repositorio: este workflow no ejecuta nada en la base real.
5. La fase de pruebas (`sql-test-engineer`, `modo: sandbox`, con `approved-plan.md`) escribe con `nb-edit.py upsert-test` pruebas con aserciones: catálogo 1–4, creación de dos perfiles con IDs distintos, normalización y correo duplicado, detalle, filtros, cambio de estado, vinculación idempotente y conflicto de otro ClerkUserId. Instala solo imágenes locales, con permiso antes de arrancar el contenedor; no descargues. Después ejecuta `python3 -B -E .agents/scripts/touched-objects.py --compact`, `sql-lint.py` y `python3 -B -E .agents/scripts/sql-sandbox.py run --base HEAD`, y escribe `RUN_DIR/gate-report.md` con comandos, exit y salidas literales. Un exit 2 con `BLOCKED (infraestructura)` sigue la regla de infraestructura de `ejecutar-fase.md` y no consume iteración; con `ERROR de uso`, corrige el comando y repítelo. La revisión final (`sql-code-reviewer`, modo `persistido`) recibe `approved-plan.md`, `persist-report.md`, `gate-report.md` y `test-report.md`. Un fallo o un `CHANGES REQUIRED` sigue «Según el veredicto». La fase de documentación de objeto (`sql-object-analyzer`) escribe cada celda Markdown exclusivamente mediante `nb-edit.py upsert-doc` y registra comando y salida. Si falla, vuelve a esa fase con feedback; no declares finalizado.
6. Vuelve a verificar los notebooks persistidos con lint y sandbox; registra el diff, pruebas, revisión y documentación en manifest. Copia `OUT_DIR/sql/contrato-gestion-usuarios.md` a `RUN_DIR/contrato-gestion-usuarios.md` y complétalo con nombres físicos, tipos, restricciones, estados/IDs, parámetros en orden, alias y las decisiones específicas del modelo aprobado. Entrega al usuario esa ruta para llevarla al back; no abras ni modifiques back/front. No hagas commits automáticos.

## Según el veredicto

1. `estado: bloqueado` o `BLOCKED (infraestructura)`, de cualquier fase o de la revisión: si es por infraestructura, aplica la regla de bloqueo de `ejecutar-fase.md`. Si la causa nombra un objeto o una celda, una dependencia o una versión fuera del plan aprobado, sigue «Enmienda del plan aprobado». En cualquier otro caso, detente e informa o pide el dato o permiso que falta.
2. `APPROVED` o `APPROVED WITH RECOMMENDATIONS`: en la revisión de diseño, sigue a la persistencia; en la revisión final, a la documentación.
3. `CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION`, o fallos de pruebas, lint o sandbox: vuelve a la fase productora que generó lo señalado, con `feedback.md` (error literal o hallazgos de `review.md`). Las pruebas las corrige `sql-test-engineer` (`modo: sandbox`), cuyo `test-report.md` pasa antes a `history/test-report.<n>.md`; una celda persistida mal, `sql-writer` con `feedback.md`. Si lo señalado son objetos de `OUT_DIR/sql` generados por `profile-installer` (plantilla del kit, no recibe `feedback.md`), detente e informa con los hallazgos: es un defecto de la plantilla y no se corrige en el RUN. Después repite pruebas, lint, sandbox y revisión. Máximo dos iteraciones por RUN, con un contador único que una enmienda no reinicia; con la tercera, detente sin persistir. Para `fallo` de una fase se mantiene el máximo de dos intentos.
4. `CHANGES REQUIRED` con `tipo_rechazo: ARQUITECTURA`: sigue «Enmienda del plan aprobado».

Con `CHANGES REQUIRED` en la revisión de diseño nunca se persiste; en la revisión final no se documenta ni se entrega.

## Enmienda del plan aprobado

1. Escribe `RUN_DIR/feedback.md` con los hallazgos de `review.md` o la causa del `bloqueado`.
2. Relanza `db-architect` con sus mismas entradas más `feedback.md`; antes, `technical-design.md` pasa a `history/technical-design.<n>.md`. Nunca le pases `approved-plan.md`: el plan aprobado lo compara el orquestador en el punto 3.
3. Reescribe `RUN_DIR/plan-propuesto.md`, valídalo con `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`, preséntalo con su diff respecto a `approved-plan.md` y espera la aprobación literal del usuario.
4. Aprobado: el plan anterior pasa a `history/approved-plan.<n>.md`; `profiles-report.md` y `test-report.md` a `history/<nombre>.enmienda-<n>.md`; `feedback.md` a `history/feedback.enmienda-<n>.md`. Añade al manifest la fila `| enmienda <n> | workflow | feedback.md | technical-design.md, approved-plan.md | ok | — | — |`.
5. La enmienda solo añade o ajusta objetos o celdas; si exige retirar uno ya escrito o persistido, detente. Máximo dos enmiendas por RUN; con la tercera, detente.
6. Reentrada: `profile-installer`, revisión de diseño, persistencia y lo que repite el punto 3 de «Según el veredicto». Si la enmienda cambia un objeto ya persistido en los notebooks, `sql-writer` lo reemplaza con `upsert`.

Antes de aprobar cualquier plan, sigue `.agents/workflows/references/decisiones-stack.md`; consulta clases, remedios y códigos que resuelve este workflow en `.agents/config/codigos.yaml`.

Cualquier orden que escriba (cargas, `nb-edit.py`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`; si falla o da `AVISO: viñeta ignorada`, corrige la lista según «Lista de archivos del plan» de `ejecutar-fase.md` y repítelo.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.
