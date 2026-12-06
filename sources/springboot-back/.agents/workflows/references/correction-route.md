# Ruta de Corrección (Backend)

Cargado solo cuando el orquestador determinó Ruta de Corrección. El Paso 0 ya se ejecutó en el orquestador y `RUN_DIR` está inicializado.

**La Ruta de Corrección no crea servicios**: ni el esqueleto de un servicio nuevo ni un gateway. Si la corrección necesita uno, detente y propón al usuario reiniciar con la Ruta Completa (Paso 1), donde la fase de diseño lo propuso en `## Servicio nuevo` y el plan lo autoriza.

## C1 — Consulta al Grafo

El workflow ejecuta `codebase-memory-mcp cli search_graph --project "<proyecto>" --name-pattern ".*<símbolo>.*"` / `codebase-memory-mcp cli trace_path --project "<proyecto>" --function-name "<símbolo>"` antes de abrir archivos, y comprueba el historial de correcciones en `knowledge-base/` con `tgrep`.

## C2 — Plan de Corrección y esperar aprobación

El workflow redacta el Plan de Corrección:
- ¿Qué se corrige?
- Código actual vs propuesto con diff
- Capacidades de la versión usadas: una línea breve junto a cada bloque de código final, con qué aprovecha y desde qué versión existe.
- ¿Puede romper algo?
- ¿Cómo se verifica?
- Verificación con reglas del proyecto
- Documentación: ¿el cambio altera comportamiento ya documentado? (Sí/No)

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

La documentación (README) va en la primera sección: la escribe `file-writer`. Las pruebas nuevas o modificadas van solo en «## Pruebas a crear o modificar»: las escribe únicamente la fase de pruebas (`qa-engineer`), en `src/test/**`.

Antes de presentar el plan para aprobación, guarda el borrador en `RUN_DIR/plan-propuesto.md` y ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`. Con exit 2, completa la sección y repite la comprobación antes de presentarlo; con otro error, detente e informa con la salida literal. Si da `AVISO: viñeta ignorada`, corrige esa viñeta. Repite esta validación tras cualquier ajuste del plan antes de volver a pedir aprobación.

```text
⏸️ ESPERANDO APROBACIÓN — Responde "aprobado" para continuar o indica los cambios necesarios.
```

- **Enmienda del plan aprobado**: vale aquí lo definido en la Ruta Completa (Paso 1e): una fase posterior que no pueda cumplir el plan devuelve `bloqueado` con la causa; el orquestador propone el cambio acotado con su diff, archiva el plan anterior en `history/approved-plan.<n>.md` con sus artefactos congelados si cambian, añade una fila al manifest con `enmienda <n>`, no consume iteraciones y respeta el tope de 2 enmiendas por feature.

- **Si el usuario aprueba**: forma `RUN_DIR/approved-plan.md` con el bloque de aprobación vigente (texto literal del usuario y fecha), seguido del cuerpo de `RUN_DIR/plan-propuesto.md` sin cambios; manifest.md registra el seguimiento y no sustituye al campo de aprobación.
  El bloque de aprobación conserva la forma requerida por los consumidores; para una operación destructiva, el texto literal debe nombrarla. Después del bloque se copia el cuerpo del plan sin cambios:
  ```markdown
  ---
  aprobacion: "<texto literal del usuario>"
  fecha: <ISO-8601>
  Documentación: sí | no
  ---
  <cuerpo íntegro de RUN_DIR/plan-propuesto.md, sin cambios>
  ```
  Avanza a C3.

## C3 — Desarrollar corrección

- **Skill**: `backend-developer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/architecture-decision.md`, `RUN_DIR/inter-service-design.md` (si existe), `RUN_DIR/data-design.md` (si existe)
- **Salida esperada**: `RUN_DIR/code-changes.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → C4.
  - `estado: fallo` | `bloqueado` → detener e informar al usuario.

## C4 — Persistir corrección

- **Skill**: `file-writer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/code-changes.md`
- **Salida esperada**: `RUN_DIR/write-report.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → completar la secuencia de escritura descrita a continuación, antes de avanzar.
  - `estado: fallo` (error de compilación Gradle):
    - Mover `code-changes.md` a `history/code-changes.<n>.md`.
    - Escribir `RUN_DIR/feedback.md` con el error de compilación.
    - Volver a C3 (consume 1 iteración del ciclo de corrección).
  - `estado: bloqueado` → detener e informar al usuario.

<!-- si devops.infraestructura=jenkins-kubernetes -->
### Generación DevOps previa a la comparación

- **Skill**: `devops-engineer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/write-report.md`, `RUN_DIR/feedback.md` (si existe); `modo: generar`, `salida: devops-generate-report.md`.
- **Salida esperada**: `RUN_DIR/devops-generate-report.md`
- **Alcance por entorno**: el plan enumera cada carpeta de devops.entornos, su sufijo, sus perfiles y sus destinos. Genera todos los aprobados; no solo la rama del momento. Los entornos existentes y la migración del pipeline requieren sus cambios expresamente aprobados. Las cuentas existentes solo se comprueban por presencia, sin lectura.
- **Condición**: inmediatamente después de escritura exitosa, solo si el plan aprobado dice `modo: generar` y lista los artefactos DevOps. Se activa por el plan aunque el diff previo no los toque. Si no lo pide, pasa directamente a la comparación.
- **Según el resultado**:
  - `estado: ok` → comparación completa y generación de diff, más abajo.
  - `estado: fallo`, `causa: artefactos` → escribir `RUN_DIR/feedback.md` y repetir esta misma fase DevOps (consume iteración del ciclo DevOps, máximo 2); al alcanzar el tope, detener e informar.
  - `estado: fallo`, `causa: codigo_diff` → escribir feedback y volver a C3; consume la iteración de DevOps y, al repetir pruebas/revisión, la del ciclo principal.
  - `estado: bloqueado` → detener e informar; infraestructura o enmienda no consume iteración de corrección.

<!-- fin -->
### Comparación completa y diff

el workflow compara el plan con el working tree con `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md`: si falta alguno o sobra alguno no declarado (exit 1), detiene el workflow e informa; un archivo extra solo vale si una enmienda lo añadió, en cuyo caso re-ejecuta el script con el plan ya enmendado. Con exit 2 o mayor, detiene el workflow e informa con la salida literal. Solo con exit 0 genera `RUN_DIR/diff.patch` con `git add -N -- <archivos tocados>` y `git diff HEAD`, y avanza a C4.5.

La lista completa del plan se compara antes de pruebas, gate y revisión. El diff incluye los archivos nuevos de todas las fases de escritura; usa la unión de sus listas `## Archivos tocados` para `git add -N -- <archivos tocados>` y luego `git diff HEAD`. Ninguna fase posterior audita un diff anterior a esta escritura.

## C4.5 — Actualizar Grafo de Código

El workflow ejecuta:
```bash
if [ "$(node .agents/scripts/stack.mjs get herramientas.codebase_memory)" = true ]; then
  python3 -I -B .agents/scripts/codebase-memory.py --indexar > "$RUN_DIR/graph-status.md" 2>&1
else
  printf '%s\n' 'OMITIDO: herramientas.codebase_memory=false' > "$RUN_DIR/graph-status.md"
fi
```
Genera `RUN_DIR/graph-status.md`. Si falla, avisa y continúa a C5.

## C5 — Pruebas condicionales

- **Skill**: `qa-engineer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/diff.patch`
- **Salida esperada**: `RUN_DIR/test-report.md`
- **Condición**: solo si la corrección toca `Service`, `Repository` u otra lógica de negocio, o si el plan crea o modifica archivos bajo `<servicio>/src/test/`
- **Según el resultado**:
  - `estado: ok` → como las pruebas nuevas ya están en el árbol, repetir `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md` y regenerar `RUN_DIR/diff.patch` antes de C6.
  - `estado: fallo`:
    - Si el fallo está en la prueba (stub, aserción o datos mal escritos), volver a C5 con `feedback.md`; solo `qa-engineer` escribe en `src/test/**`. Máximo dos intentos; no consume iteración del ciclo.
    - Si está en el código, anotar las correcciones de `test-report.md` en `RUN_DIR/feedback.md`, repetir comparación y `diff.patch` como en `ok`, y seguir a C6 (comprobaciones completas).
  - `estado: bloqueado` → detener e informar al usuario.

## C6 — Revisión de calidad y Static Analysis Gate

- **Skill**: `code-reviewer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/diff.patch`, `RUN_DIR/write-report.md`, `RUN_DIR/test-report.md` (si existe), `RUN_DIR/graph-status.md` (si existe)
- **Salida esperada**: `RUN_DIR/review.md`
- **Condición**: siempre
- **Según el resultado**:
<!-- si devops.infraestructura=jenkins-kubernetes -->
  - `veredicto: APPROVED` o `APPROVED WITH RECOMMENDATIONS` → antes de avanzar, ejecuta `node .agents/scripts/sonar-diff-gate.mjs --comprobar-recibo RUN_DIR/gate-recibo.json`; si falla, repite la revisión una vez sin consumir iteración (si vuelve a fallar, detente e informa). Si pasa y el diff toca `build.gradle` (versión o nombre), `application*.yaml` (puerto, context-path o variables de base), un `Dockerfile`, `devops/` o el archivo de `devops.jenkinsfile`, C6.5; si no, C7.
<!-- si devops.infraestructura=ninguna -->
  - `veredicto: APPROVED` o `APPROVED WITH RECOMMENDATIONS` → antes de avanzar, ejecuta `node .agents/scripts/sonar-diff-gate.mjs --comprobar-recibo RUN_DIR/gate-recibo.json`; si falla, repite la revisión una vez sin consumir iteración (si vuelve a fallar, detente e informa). Si pasa, C7; registra en el manifest "DevOps: omitido, sin infraestructura declarada".
<!-- fin -->
  - `veredicto: CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION`, o cualquier veredicto con fallos anotados en `RUN_DIR/feedback.md` en C5:
    - Mover `code-changes.md` a `history/code-changes.<n>.md`.
    - Añadir a `RUN_DIR/feedback.md` los hallazgos de `review.md`: un único feedback con todo lo pendiente.
    - Volver a C3 una sola vez (consume 1 iteración del ciclo de corrección).
  - `veredicto: CHANGES REQUIRED` con `tipo_rechazo: ARQUITECTURA`:
    - Pausa de confirmación con el usuario antes de escalar a Ruta Completa. Si el usuario confirma: ejecutar limpieza git con las rutas de `## Archivos tocados`, mover los archivos de `RUN_DIR` (salvo `request.md` y `manifest.md`) a `history/attempt-<n>/`; si `herramientas.codebase_memory` es `true`, ejecutar `python3 -I -B .agents/scripts/codebase-memory.py --indexar` e iniciar Ruta Completa desde el Paso 1a (consume 1 reinicio).
  - `veredicto: BLOCKED (infraestructura)` → detener e informar al usuario sin consumir iteraciones.

<!-- si devops.infraestructura=jenkins-kubernetes -->
## C6.5 — DevOps condicional (validar)

- **Skill**: `devops-engineer`
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/diff.patch`, `RUN_DIR/devops-generate-report.md` (si existe); `modo: validar`, `salida: devops-report.md`.
- **Salida esperada**: `RUN_DIR/devops-report.md`
- **Condición**: solo si el diff toca `build.gradle` (versión o nombre), `application*.yaml` (puerto, context-path o variables de base), un `Dockerfile`, `devops/` o el archivo de `devops.jenkinsfile`. Los artefactos autorizados en modo generar ya se escribieron antes del comparador y fueron incluidos en pruebas, gate y revisión; aquí no se generan de nuevo.
- **Según el resultado**:
  - `estado: ok` → C7; conservar las observaciones sobre incoherencias preexistentes. Mostrar al usuario en el resumen final los servicios «no incorporados» del informe e indicar que se incorporan con `.agents/workflows/incorporate-service.md`.
  - `estado: fallo`, `causa: codigo_diff` → escribir `RUN_DIR/feedback.md` y volver a C3 (consume iteración de DevOps; máximo 2).
  - Si faltan artefactos de un servicio en alcance, `estado: bloqueado` → proponer enmienda del plan para modo generar, sin atribuirlo al código ni consumir iteración de corrección.
  - `estado: bloqueado` por infraestructura → detener e informar sin consumir iteración de corrección.
<!-- fin -->

## C7 — Actualizar Base de Conocimiento

- **Skill**: `knowledge-writer` (modo `escribir`)
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/approved-plan.md`, `RUN_DIR/diff.patch`, `tipo: fix`
- **Salida esperada**: `RUN_DIR/knowledge-report.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → C8.
  - `estado: fallo` → registrar advertencia y continuar a C8.

## C8 — Verificar vinculación de Base de Conocimiento

- **Skill**: `knowledge-writer` (modo `verificar`)
- **Ejecución**: subagente (ver `.agents/workflows/references/ejecutar-fase.md`)
- **Entrada**: `RUN_DIR/knowledge-report.md`
- **Salida esperada**: `RUN_DIR/link-check.md`
- **Condición**: siempre
- **Según el resultado**:
  - `estado: ok` → C8.5.
  - `estado: fallo` | `bloqueado` → bloquear el commit; invocar una vez `knowledge-writer` en `modo: escribir`, con `approved-plan.md`, `diff.patch` y `feedback.md` (las notas con `estado_vinculacion: pendiente` y su causa), para que corrija su frontmatter; después repetir la verificación una sola vez. Si vuelve a fallar, detener e informar al usuario con las notas pendientes.

## C8.5 — Prueba en vivo

- **Condición**: `backend.prueba_viva` de `.agents/stack.yaml` es `true`. El orquestador lo lee con `node .agents/scripts/stack.mjs get backend.prueba_viva`; si es `false`, escribe `RUN_DIR/live-test.md` con `estado: omitido` y el motivo, y avanza a C9. Un cambio de solo pruebas (sin tocar `src/main` ni contratos) deja C8.5 con `estado: omitido`, motivo `sin cambio de producción`, y avanza a C9.
- **Ejecución**: la hace el propio workflow (orquestador), no un subagente. Registra el resultado en `RUN_DIR/live-test.md` con: servicio, arranque usado, petición, status y cuerpo literal de cada respuesta.

Con `backend.prueba_viva` en `true`, tras la revisión:

1. Arranca el servicio de la corrección **con su perfil local**, como lo arrancaría el usuario; no pases valores de configuración por la línea de comandos y no escribas ni leas credenciales: las aporta el entorno (ver la regla de credenciales de `.agents/rules/architecture-rules.md`).
2. Espera a que el puerto del servicio acepte conexiones. Haz una petición `GET` a la ruta corregida y comprueba que responde lo esperado. Si la corrección escribe, haz como máximo un `POST` de prueba con un código reconocible, y nada más.
3. Para el servicio y comprueba que el puerto queda libre.

- **Según el resultado**:
  - `estado: ok` → C9.
  - `estado: fallo` (la respuesta no es la esperada, incluida una respuesta fuera del contrato de error declarado en `api_error.campo_mensaje` y `api_error.campo_codigo` de `.agents/stack.yaml` (con código `null`, solo mensaje)): registra la respuesta literal en `RUN_DIR/live-test.md`, escribe `RUN_DIR/feedback.md` con la diferencia observada vs esperada y vuelve a C3 (consume 1 iteración del ciclo de corrección).
  - `estado: bloqueado` (el servicio no arranca o no alcanza la base de pruebas): detener e informar al usuario con la causa literal del arranque; normalmente nombra la variable de entorno que falta. No consume iteraciones.

## C9 — Confirmar cambios atómicamente en Git

El workflow ejecuta:
```bash
git status --porcelain
git add -- <rutas explícitas>
git commit -m "fix: <descripcion-de-la-correccion>"
```
En un cambio de solo pruebas (sin tocar `src/main` ni contratos), el commit usa el prefijo `test:` en lugar de `fix:`. La nota de conocimiento registrada en C7 usa `tipo: fix`.
La lista de rutas es la unión de `## Archivos tocados` de todas las salidas del intento aprobado y las notas listadas en `knowledge-report.md`. Antes de añadir, compara `git status --porcelain` con esa lista; si queda cualquier archivo modificado o sin seguimiento fuera de ella, detente e informa al usuario sin añadirlo ni descartarlo. Inmediatamente tras el commit, invoca `python3 -I -B .agents/scripts/codebase-memory.py --indexar`.

Antes de aprobar o enmendar el plan, aplica `.agents/workflows/references/decisiones-stack.md`; incluye el registro entre los archivos aprobados si cambia.

Antes de aprobar el plan de esta ruta, aplica el párrafo común de perfiles y DevOps de `.agents/workflows/references/decisiones-stack.md`.

Solo con `herramientas.codebase_memory: true`, resuelve `<proyecto>` con `python3 -I -B .agents/scripts/codebase-memory.py --resolver` (exit 0) antes de las consultas. Un resultado vacío requiere comprobar cobertura con `check_index_coverage` y, si hay duda, buscar en fuente.

Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.

`approved-plan.md` no se edita después de aprobarlo salvo con una enmienda aprobada. Si el comparador da «FALLO: faltan archivos declarados», «renombrado no aplicado», «retirada del índice no aplicada» o «falta ruta ignorada/excluida», o el preflight da `PLAN_ARCHIVOS`, sigue el remedio de `PLAN_ARCHIVOS` de `.agents/config/codigos.yaml`; cualquier otro fallo del comparador, detente y repórtalo.
