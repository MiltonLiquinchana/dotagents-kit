---
description: Añade autenticación Clerk a un gateway existente mediante un plan aprobado y sin sobrescribir seguridad existente.
---
<!-- si-archivo integraciones.autenticacion=clerk -->

# Añadir autenticación al gateway

### Paso 1: Precondiciones e inventario

Ejecuta `bash .agents/scripts/preflight.sh --workflow add-authentication --fase entrada`. Con bloqueo no avances. Crea RUN_DIR fuera de `.agents/` y manifest.md. Lee `backend.gateway` con `node .agents/scripts/stack.mjs get backend.gateway`; debe identificar un gateway existente. Si es null o no se identifica de forma segura, informa y detente: este workflow no crea servicios. El usuario ya habrá elegido Clerk y regenerado; nunca edites stack.yaml.

Localiza SecurityConfig y cualquier SecurityWebFilterChain equivalente, sin depender solo del nombre del archivo. Si ya hay seguridad, informa del estado y termina sin escribir en el proyecto; su adaptación exige un plan específico. Inventaría build.gradle, paquete, configuración pública y perfiles. Lee configuración solo con `servicios.py config`: para inventariar, `--listar-claves` (nombres por documento, sin valores); después consulta con `--claves` solo las claves necesarias. Admite `application*.yaml`, `application*.yml` y `application*.properties`, con el mismo enmascarado en los tres. Nunca leas `application-feature.yaml` ni `application-feature.properties`, ni enmascares archivos con `sed`; consulta únicamente la salida segura del lector. No leas secretos, `.env*`, kubeconfig ni `account/`.

### Paso 2: Plan y aprobación

Escribe `RUN_DIR/request.md` con la solicitud literal del usuario. Invoca `context-analyzer` con `request.md`; su salida es `RUN_DIR/context.md`. Después invoca `spring-architect` con `request.md` y `context.md`; su salida es `RUN_DIR/architecture-decision.md`. Invoca `microservices-architect` con `request.md`, `context.md` y `architecture-decision.md`; su salida es `RUN_DIR/inter-service-design.md`. Con esos artefactos redacta `RUN_DIR/plan-propuesto.md`. El plan identifica modo autenticacion, gateway, paquete, dependencia `org.springframework.boot:spring-boot-starter-oauth2-resource-server` si falta, clase nueva y configuración global de issuer. Lista cada ruta en `## Archivos a crear o modificar`. Solo se publica lo aprobado: enumera incluso los matchers de Actuator de la plantilla y pide aprobación expresa de cualquier ruta adicional por método y prefijo; nunca publiques CRUD administrativo ni añadas roles.
<!-- si devops.infraestructura=jenkins-kubernetes -->
Enumera sufijos de todos los perfiles locales y documentos activados por k8s solo para entradas con desplegar true. El issuer local sale de integraciones.clerk_issuer_uri y el de cada destino de devops.entornos.<carpeta>.clerk_issuer_uri. Conserva rutas, CORS y recursos existentes. No se modifica Jenkinsfile ni se generan cuentas en esta instalación.
<!-- fin -->
Pide aprobación literal antes de producir cambios aplicables; forma approved-plan.md con la aprobación literal y fecha exigidas por su consumidor, seguidas del cuerpo del plan propuesto sin cambios; manifest.md no sustituye al campo de aprobación.

### Paso 3: Propuesta y escritura

Invoca `service-creator` en modo autenticacion con approved-plan.md para producir code-changes.auth.md y service-report.md. No crea servicio ni asigna puertos. Si detecta seguridad preexistente, termina informando y no llames a escritura. Si la propuesta está ok, invoca `file-writer` con ella y el plan aprobado; produce write-report.md y aplica únicamente archivos autorizados. No reemplaces application.yaml completo, no siembres rutas/CORS de nuevo, no dupliques dependencia o documento de perfil.

### Paso 4: Comparación, pruebas y revisión

Ejecuta comparar-plan.py con la lista completa aprobada según su CLI; un desajuste vuelve a escritura. Genera diff.patch con `git add -N` para archivos nuevos aprobados y `git diff HEAD` antes de pruebas. Invoca `qa-engineer`: pide permiso antes del primer Gradle y usa `./gradlew --offline compileJava test`. Si el plan añade `spring-boot-starter-oauth2-resource-server` y no está en la caché, la primera ejecución va sin `--offline`, con permiso expreso de red; las siguientes, con `--offline`; JWT y servicios externos simulados, sin Clerk real. Comprueba rechazo sin token, aceptación con JWT simulado, CORS y únicamente los matchers públicos aprobados. Ejecuta el gate local del flujo habitual y `code-reviewer`; el orquestador acepta `APPROVED` o `APPROVED WITH RECOMMENDATIONS` solo tras `node .agents/scripts/sonar-diff-gate.mjs --comprobar-recibo RUN_DIR/gate-recibo.json` y, si falla, repite la revisión una vez sin consumir iteración (si vuelve a fallar, detente e informa). Si una comprobación necesita acceso no autorizado, detente y registra el bloqueo. No instales ni descargues dependencias sin permiso.

### Paso 5: Documentación

Invoca `tech-writer` y entrega docs-summary.md, manifest y resultados. Informa del issuer público de cada perfil configurado, sin copiar valores privados. Una segunda instalación debe detectar la seguridad existente y no escribir. No alteres el contrato de errores.

## Transiciones y entrega

Cada fase se ejecuta según `.agents/workflows/references/ejecutar-fase.md`. Valida su artefacto y estado antes de avanzar y registra la fila de la tabla de fases de `manifest.md` según `.agents/workflows/references/ejecutar-fase.md`. `fallo` de una fase de diseño o propuesta vuelve a esa misma fase con feedback.md, máximo dos intentos; si se agotan, detente. El `fallo` de `file-writer` (compilación), de las pruebas o de `tech-writer` sigue el punto 3 de «Según el veredicto»; `bloqueado` sigue «Según el veredicto». Una ampliación de archivos o dependencias sigue «Enmienda del plan aprobado». No hagas commits automáticos.

## Según el veredicto

1. `estado: bloqueado` o `BLOCKED (infraestructura)`, de cualquier fase o de la revisión: si es por infraestructura, aplica la regla de bloqueo de `ejecutar-fase.md`. Si la causa nombra un archivo, una dependencia o una versión fuera del plan aprobado, sigue «Enmienda del plan aprobado». En cualquier otro caso, detente e informa o pide el dato o permiso que falta.
2. `APPROVED` o `APPROVED WITH RECOMMENDATIONS`: continúa solo tras comprobar el recibo como indica el paso 4.
3. `CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION`, o fallos de comparación, compilación o pruebas: vuelve a la fase productora que generó lo señalado, con `feedback.md` (error literal o hallazgos de `review.md`). La propuesta del gateway la corrige `service-creator` en modo autenticacion; las pruebas, `qa-engineer`; un desajuste de escritura, `file-writer`. Antes de volver, sus artefactos de salida (`code-changes.auth.md` y `service-report.md` en el caso de `service-creator`) pasan a `history/<nombre>.<n>.md`. Después repite escritura, comparación, pruebas, gate y revisión. Máximo dos iteraciones por RUN, con un contador único que una enmienda no reinicia; con la tercera, detente. Para `fallo` de una fase se mantiene el máximo de dos intentos. Un `fallo` de `tech-writer` por documentación que falta en el código vuelve a la fase productora de ese código y repite después la revisión.
4. `CHANGES REQUIRED` con `tipo_rechazo: ARQUITECTURA`: sigue «Enmienda del plan aprobado».

## Enmienda del plan aprobado

1. Escribe `RUN_DIR/feedback.md` con los hallazgos de `review.md` o la causa del `bloqueado`.
2. Relanza `spring-architect` y `microservices-architect` con sus mismas entradas más `feedback.md`; antes, su salida anterior pasa a `history/<artefacto>.<n>.md`. Nunca les pases `approved-plan.md`: el plan aprobado lo compara el orquestador en el punto 3.
3. Reescribe `RUN_DIR/plan-propuesto.md`, valídalo con `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`, preséntalo con su diff respecto a `approved-plan.md` y espera la aprobación literal del usuario.
4. Aprobado: el plan anterior pasa a `history/approved-plan.<n>.md`; `code-changes.auth.md`, `service-report.md` y `write-report.md` a `history/<nombre>.enmienda-<n>.md`; `feedback.md` a `history/feedback.enmienda-<n>.md`. Añade al manifest la fila `| enmienda <n> | workflow | feedback.md | architecture-decision.md, inter-service-design.md, approved-plan.md | ok | — | — |`.
5. La enmienda solo añade o ajusta archivos; si exige retirar uno ya escrito, detente. Máximo dos enmiendas por RUN; con la tercera, detente.
6. Reentrada: `service-creator` en modo autenticacion, `file-writer` y lo que repite el punto 3 de «Según el veredicto».

## Entrega

La entrega enumera archivos realmente modificados, rutas públicas aprobadas, resultados y salidas literales; no da por ejecutadas comprobaciones que no se hayan podido hacer. El usuario configura los valores de las variables fuera de stack.yaml; nunca se solicitan, leen ni publican credenciales.

Antes de aprobar cualquier plan, sigue `.agents/workflows/references/decisiones-stack.md`; consulta clases, remedios y códigos que resuelve este workflow en `.agents/config/codigos.yaml`.

Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`; si falla o da `AVISO: viñeta ignorada`, corrige la lista según «Lista de archivos del plan» de `ejecutar-fase.md` y repítelo.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.

`approved-plan.md` no se edita después de aprobarlo salvo con una enmienda aprobada (sigue «Enmienda del plan aprobado»). Si el comparador da «FALLO: faltan archivos declarados», «renombrado no aplicado», «retirada del índice no aplicada» o «falta ruta ignorada/excluida», o el preflight da `PLAN_ARCHIVOS`, sigue el remedio de `PLAN_ARCHIVOS` de `.agents/config/codigos.yaml`; cualquier otro fallo del comparador, detente y repórtalo.
