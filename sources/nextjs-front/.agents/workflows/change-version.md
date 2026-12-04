---
description: Planificar y aprobar un cambio de versión del front y su documentación.
---

# Cambiar una versión del front

Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Una orden de lote con `--todos` o `--servicios` es una sola orden. La prohibición de bucles y scripts por lotes se refiere a lanzar varias órdenes, no a seleccionar varios servicios en una orden. Para `asociar` y `resolver-bom`, agrupa por tecnología: una vista previa y una confirmación con `--huella` por tecnología y, para `asociar`, versión documental. No hagas un bucle de órdenes con `--servicio`; solo `--quitar` y `--sin-documentacion` siguen siendo individuales. Presenta el `resumen` completo y la ruta `diff_archivo`; si es `null`, presenta el diff en línea. Pide aprobación de ese resumen y confirma con la huella exacta de la vista previa que vio el usuario. Confirmar otro lote o cargar fuentes de otra tecnología o versión no caduca la huella de un lote; puedes aprobar varias vistas previas juntas y confirmarlas seguidas, salvo un `asociar` de la misma tecnología que un `resolver-bom` pendiente: confirma antes el `resolver-bom` y haz después la vista previa del `asociar`. Si haces otra vista previa, vuelve a pedir aprobación antes de confirmar. Presenta los `omitidos` como pendientes con su motivo. Ante `LOTE` con `fallos`, repite la vista previa con `--servicios` sin los que fallan y trátalos aparte; nunca sustituyas el lote por un bucle por servicio. Esta excepción permite recalcular la vista previa del subconjunto; la escritura sigue esperando aprobación de su resumen.

1. **Preflight y diagnóstico inicial.**
   - Ejecuta `bash .agents/scripts/preflight.sh --workflow change-version --fase entrada`. Conserva salida y exit: los códigos y clases están en `.agents/config/codigos.yaml`. Exit 1 detiene; PREPARACION solo permite proponer el comando con permiso y repetir, nunca seguir como pendiente. Exit 2 es error de uso. Exit 0 permite elaborar el plan, sin dar por pasados controles omitidos.
   - Ejecuta `node .agents/scripts/inventario-versiones.mjs` y conserva su JSON para la tabla de cambios. No ejecutes Groovy ni resuelvas expresiones fuera del enlace literal local admitido.

2. **Destino desde `stack.yaml` y alcance.**
   - Compara `frontend.version` de `.agents/stack.yaml` con `next` del inventario/código.
   - Si difieren, propone por sí solo el cambio hacia lo que dice `stack.yaml` (tabla antes/después) y pide confirmación.
   - Solo pregunta la versión cuando el usuario quiere cambiar algo que `stack.yaml` no fija (otra dependencia) o cuando `stack.yaml` y el código ya coinciden. En ese caso el plan enumera las líneas de `.agents/stack.yaml` que edita el usuario y la escritura espera a que lo haga.
   - Si el usuario no quiere subir el código, la alternativa es que él vuelva `frontend.version` en `.agents/stack.yaml` a la versión del código.
   - `frontend-architect` prepara un único plan con tabla antes/después, motivo, `package.json` y lock afectados, compatibilidad y pruebas. No confundas Next, React y TypeScript.

3. **Documentación y citas antes de escribir.**
   - Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.
   - Prepara/carga documentación de las versiones literales de destino aprobadas con `.agents/workflows/preparar-documentacion.md`, usando la excepción de change-version solo para `preparar` y `cargar` (nunca `asociar`). URL, asociaciones y archivos con aprobación explícita. Ante `PLAZO`, repite una sola vez la misma orden `cargar` ya aprobada, con todos sus flags, sin añadir `--revalidar` y sin pedir otra aprobación; si vuelve a fallar, detente e informa el motivo. Con un lote, se sigue el tratamiento del lote de `preparar-documentacion.md`.
   - Citas de compatibilidad obtenidas con `documentacion.py preguntar ... --version V` entran al plan como `datos_verificados`. Si falta concretar una URL, se aprueba como enmienda del mismo plan.
   - Si no hay fuente en catálogo para una compatibilidad, el plan lo dice y propone ampliar catálogo o seguir sin cita; decide el usuario.

4. **Plan de cambios.**
   - Si cambia Next y `stack.yaml` y el código ya coinciden pero el usuario quiere otra versión, el plan enumera `frontend.version` como línea que edita el usuario en `.agents/stack.yaml`. Si `stack.yaml` ya trae el destino, no hay líneas que editar. Las versiones no resolubles se muestran y se pide decisión; no se instalan dependencias para adivinarlas.
   - Incluye fuentes de la nueva versión, vínculos del servicio raíz (`.`) y notebooks anteriores archivables sin usuarios.

5. **Aprobación.** Pide aprobación del plan completo. Si el usuario debe editar `stack.yaml`, espera sus ediciones antes de escribir.

6. **Escritura.** Tras las ediciones del stack por el usuario (si tocan), `file-writer` cambia solo los manifiestos y lock aprobados. La actualización del lock y sus comandos deben constar en el plan; pide permiso para instalaciones o descargas. No aceptes rangos para Next.

7. **Asociación y archivo de documentación.** Tras aplicar el cambio aprobado, ejecuta las preparaciones aprobadas y asocia por tecnología y versión mediante `asociar --todos --tecnologia TECNOLOGIA --version VERSION`, o `--servicios` con el alcance aprobado (`.` para raíz). Presenta `resumen` y `diff_archivo` y confirma con `--confirmar --huella HUELLA` de esa vista previa aprobada; presenta omitidos y trata `LOTE` como indica preparar-documentacion; archiva la versión anterior solo sin usuarios y con confirmación. Si se vuelve atrás, propone reactivar el notebook existente, sin duplicarlo. Conserva JSON, Markdown y salidas literales.
   - Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

8. **Verificación propia.**
   - `node .agents/scripts/comprobar-versiones.mjs`
   - `tsc --noEmit` con el gestor de `frontend.gestor_paquetes` (`npx tsc --noEmit`, `pnpm exec tsc --noEmit` o `yarn tsc --noEmit`), con permiso del usuario; el ruido de `.next/types` se trata como dice `skills/file-writer/SKILL.md:44`.
   - `python3 -I -B .agents/scripts/comprobar-documentacion.py` (estricto, sin argumentos). Para el éxito de change-version solo cuentan las tecnologías/versiones cambiadas; el resto va a pendientes (una línea que no encaje en el formato se trata como pendiente, nunca como éxito).
   - Pruebas completas: opcionales; fallos por entorno se informan aparte y el workflow no falla por ello.

9. **Cierre (sin `preflight.sh`).**
   - No ejecutes `bash .agents/scripts/preflight.sh`.
   - Indica al usuario: «Haz commit de los cambios y ejecuta `bash .agents/scripts/preflight.sh`» como paso suyo.
   - Muestra versiones finales, comprobaciones propias y pendientes con remedio. Nunca muestres credenciales.

Antes de aprobar cualquier plan, sigue `.agents/workflows/references/decisiones-stack.md`; consulta clases, remedios y códigos que resuelve este workflow en `.agents/config/codigos.yaml`.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`; si falla o da `AVISO: viñeta ignorada`, corrige la lista según «Lista de archivos del plan» de `ejecutar-fase.md` y repítelo.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.
