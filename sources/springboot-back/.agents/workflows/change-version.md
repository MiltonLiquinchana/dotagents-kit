---
description: Planificar y aprobar un cambio coordinado de versión en todos los servicios.
---

# Cambiar una versión del back

Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.

Una orden de lote con `--todos` o `--servicios` es una sola orden. La prohibición de bucles y scripts por lotes se refiere a lanzar varias órdenes, no a seleccionar varios servicios en una orden. Para `asociar` y `resolver-bom`, agrupa por tecnología: una vista previa y una confirmación con `--huella` por tecnología y, para `asociar`, versión documental. No hagas un bucle de órdenes con `--servicio`; solo `--quitar` y `--sin-documentacion` siguen siendo individuales. Presenta el `resumen` completo y la ruta `diff_archivo`; si es `null`, presenta el diff en línea. Pide aprobación de ese resumen y confirma con la huella exacta de la vista previa que vio el usuario. Confirmar otro lote o cargar fuentes de otra tecnología o versión no caduca la huella de un lote; puedes aprobar varias vistas previas juntas y confirmarlas seguidas, salvo un `asociar` de la misma tecnología que un `resolver-bom` pendiente: confirma antes el `resolver-bom` y haz después la vista previa del `asociar`. Si haces otra vista previa, vuelve a pedir aprobación antes de confirmar. Presenta los `omitidos` como pendientes con su motivo. Ante `LOTE` con `fallos`, repite la vista previa con `--servicios` sin los que fallan y trátalos aparte; nunca sustituyas el lote por un bucle por servicio. Esta excepción permite recalcular la vista previa del subconjunto; la escritura sigue esperando aprobación de su resumen.

1. **Preflight y diagnóstico inicial.**
   - Ejecuta `bash .agents/scripts/preflight.sh --workflow change-version --fase entrada`. Conserva salida y exit: los códigos y clases están en `.agents/config/codigos.yaml`. Exit 1 detiene; PREPARACION solo permite proponer el comando con permiso y repetir, nunca seguir como pendiente. Exit 2 es error de uso. Exit 0 permite elaborar el plan, sin dar por pasados controles omitidos.
   - Ejecuta el canario de SonarQube: `node .agents/scripts/sonar-diff-gate.mjs --canary`. Pasa solo si aparece `java:S2077`. Exit 2 es `BLOCKED (infraestructura)`: detente e informa con la causa literal antes del plan, y repite el canario cuando el usuario indique que lo resolvió. Cualquier otro exit distinto de 0 detiene el workflow con la salida literal, incluido un bloqueo que pida permiso para registrar el proyecto. La orden puede pedir permiso de red (`## Comandos que pueden pedir permiso`).
   - Ejecuta `node .agents/scripts/inventario-versiones.mjs` y conserva su JSON para la tabla de cambios. No ejecutes Groovy ni resuelvas expresiones fuera del enlace literal local admitido.

2. **Destino desde `stack.yaml` y alcance.**
   - Al empezar, el orquestador escribe en `RUN_DIR` `request.md` con la solicitud literal del usuario, y
     `context-analyzer` escribe `context.md` con su salida.
   - Compara `backend.java` y `backend.spring_boot` de `.agents/stack.yaml` con el inventario del código (`inventario-versiones.mjs`: Java declarada por servicio y Spring Boot/plugins observados).
   - Si difieren, propone por sí solo el cambio hacia lo que dice `stack.yaml`, con tabla antes/después por servicio y artefacto afectado, y pide confirmación. No preguntes la versión destino cuando `stack.yaml` ya la fija.
   - Solo pregunta la versión cuando el usuario quiere cambiar algo que `stack.yaml` no fija (una librería/coordenada concreta) o cuando `stack.yaml` y el código ya coinciden. En ese caso el plan enumera las líneas de `.agents/stack.yaml` que edita el usuario y la escritura espera a que el usuario las edite.
   - Si el usuario no quiere subir el código, la alternativa es que él vuelva `backend.java` y/o `backend.spring_boot` en `.agents/stack.yaml` a la versión del código.
   - `context-analyzer` identifica todos los servicios afectados por la dependencia, plugin, BOM o Java. `spring-architect` prepara un único plan; `microservices-architect` revisa compatibilidad entre servicios cuando corresponda. Alinea todas las versiones compartidas, incluidas pruebas y procesadores.
   - Si la tabla antes/después cambia `backend.java` o el control de versiones bloquea por el wrapper, incluye por servicio el wrapper actual (`gradle_wrapper` del inventario), el destino y el mínimo para ejecutar esa Java según `.agents/config/gradle-java.json`. El destino debe admitir el JDK del nodo y el JDK local que ejecutará Gradle; cita sus versiones ya decididas en stack.yaml; pregunta solo si el código o jdk_url las contradicen o falta el dato necesario, sin confundirlas con el toolchain. Si Java no figura en la tabla o el wrapper no es resoluble/comparable, declara la limitación y pide al mantenedor que amplíe la tabla o al usuario que confirme la compatibilidad antes de aprobar el destino; no inventes un mínimo.

3. **Plan de documentación y citas (antes de escribir builds).**
   - Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.
   - Para las versiones **literales de destino** aprobadas en la tabla (JDK, Spring Boot, plugins y dependencias con versión literal): prepara y carga documentación con `.agents/workflows/preparar-documentacion.md`, invocado con la excepción de change-version (versiones de destino aprobadas, no las del inventario actual) solo para `preparar` y `cargar`, nunca para `asociar`. Todas las URL, asociaciones, archivos y reactivaciones requieren aprobación. Ante `PLAZO`, repite una sola vez la misma orden `cargar` ya aprobada, con todos sus flags, sin añadir `--revalidar` y sin pedir otra aprobación; si vuelve a fallar, detente e informa el motivo. Con un lote, se sigue el tratamiento del lote de `preparar-documentacion.md`.
   - Obtén citas de compatibilidad con `python3 -I -B .agents/scripts/documentacion.py preguntar TECNOLOGIA PREGUNTA --version V` y regístralas en el plan como `datos_verificados` (Spring Boot con Java: B14). Si falta concretar una URL, se aprueba como enmienda del mismo plan antes de cargarla.
   - Para Gradle/Java cita `.agents/config/gradle-java.json`: registra en el plan su `fuente`, `verificado` y el mínimo de `minimos` para ejecutar Gradle. Gradle se respalda con esa tabla, sin preparar, cargar ni asociar documentación de Gradle en el catálogo; esta compatibilidad queda exceptuada de la ampliación genérica indicada abajo.
   - Las tecnologías con `bom_propiedad` (Lombok; con gateway, Spring Cloud Gateway) cuya versión real depende del build se documentan **después** de escribir.
<!-- si devops.infraestructura=jenkins-kubernetes -->
     Incluye Spring Cloud Kubernetes cuando se use.
<!-- fin -->
     Ejecuta `python3 -I -B .agents/scripts/documentacion.py resolver-bom --todos --tecnologia TECNOLOGIA`; para limitarte a servicios concretos del plan, usa `--servicios a,b,c`. Resuelve la tecnología en una sola vista previa antes de preparar sus notebooks. Presenta `resumen` y `diff_archivo` y, con aprobación de esa vista previa, repite la misma orden con `--confirmar --huella HUELLA`. Necesita acceso a repo1.maven.org; sin él solo reutiliza resoluciones vigentes, con aviso `BOM_RED`, o bloquea si no las hay. No ejecutes un lote por servicio. Al cambiar el tren de Spring Cloud hay que repetir `resolver-bom` para las tecnologías con `bom_propiedad` de esa BOM. El comportamiento bom_gestionado sigue usando la versión documental de la propia BOM. El plan declara que esa compatibilidad queda sin cita previa. Si `documentacion.py` responde `REGISTRO_SOLO_LECTURA` (es suyo, no del preflight ni de `config/codigos.yaml`), detente y pide al usuario que dé a la herramienta permiso de escritura sobre `.agents`; no repitas el comando hasta que lo confirme ni edites el registro a mano.
   - Si una compatibilidad no tiene fuente en el catálogo (p. ej. `io.spring.dependency-management` no catalogado), el plan lo dice explícitamente y propone ampliar el catálogo del proyecto (sección «Ampliar» de `preparar-documentacion.md`) o seguir sin cita; decide el usuario.

4. **Plan de cambios y datos de entorno (aprobación previa).**
   - Tabla antes/después de cada cambio de versión, con una columna «Cita» obligatoria por fila, motivos, archivos exactos y pruebas de cada servicio afectado. Formas válidas de «Cita»: la cita de `python3 -I -B .agents/scripts/documentacion.py preguntar` (`datos_verificados`), la entrada de `.agents/config/gradle-java.json` (para Gradle/Java) o «después de escribir» para las tecnologías con `bom_propiedad`. No se pide aprobación del plan mientras haya una fila sin ninguna de ellas.
   - Si se sube el wrapper, enumera por servicio `gradlew`, `gradlew.bat`, `gradle/wrapper/gradle-wrapper.jar` y `gradle/wrapper/gradle-wrapper.properties` entre los archivos a modificar. Incluye la versión destino, su suma SHA-256 publicada y la fuente de esa suma para aprobación, el JDK compatible con el wrapper actual que ejecutará la actualización y el permiso necesario para Gradle y red. Si el JDK local ya es el nuevo y el wrapper actual no lo admite, acuerda primero un JDK compatible para ejecutar el comando.
   - Si cambia Java, lee `backend.jdk_ruta_desarrollo`: con `null` no toques esa propiedad. Con ruta, incluye `python3 -I -B .agents/scripts/servicios.py escribir-jdk-ruta <servicio>...` para los servicios aprobados, sin abrir `gradle.properties`. Si la ruta no contiene la versión nueva, enumera la clave entre las que confirma y edita el usuario y espera antes de escribir. Nunca inventes rutas.
   - Si afecta `backend.java` o `backend.spring_boot` y `stack.yaml` y el código ya coinciden pero el usuario quiere otra versión, el plan enumera las líneas de `.agents/stack.yaml` que editará el usuario. Si `stack.yaml` ya trae el destino, no hay líneas que editar. Ningún agente edita el stack.
<!-- si devops.infraestructura=jenkins-kubernetes -->
   - Cita los datos de entorno ya decididos en stack.yaml, incluidos devops.java_home_nodo, devops.java_home_contenedor y devops.jdk_url, sin pedir confirmación de nuevo. Incluye los artefactos existentes que dependen de esas claves. Solo si el código o jdk_url contradicen los datos, muestra la contradicción y pide la decisión y edición del usuario; si falta un dato necesario, pregúntalo, sin descargar ni inventar rutas.
   - Antes de pedir aprobación ejecuta `python3 -I -B .agents/scripts/servicios.py entornos` y `python3 -I -B .agents/scripts/servicios.py validar-entornos`. Si `validar-entornos` falla por datos de un servicio (puerto no resoluble o varios puertos distintos), repórtalo con el remedio indicado por el script y **sigue**: inclúyelo en la lista de pendientes del plan (dentro de este bloque marcado) sin intentar arreglarlo ni bloquear el flujo de change-version por ello.
<!-- fin -->
   - Incluye la documentación de la nueva versión, los vínculos de cada servicio y qué notebooks anteriores podrán archivarse cuando no tengan usuarios.
   - **Perfiles (antes de pedir permiso para Gradle):** ejecuta `python3 -I -B .agents/scripts/servicios.py perfiles` por servicio afectado. Informa perfil activo, existencia de su archivo y **nombres** de variables que necesita (sin valores). Consulta `perfiles[].nombre`, `perfiles[].existe` y `perfiles[].variables`, y muestra también `esperados[]` y `faltan[]`. Si falta un archivo esperado, dilo; no crees perfiles. Si `spring.profiles.active` es variable de entorno o faltan datos, dilo como no determinable/limitación y no lo atribuyas a versiones. Esto no bloquea el cambio de versiones: va a pendientes con remedio cuando corresponda.
   - Al pedir permiso para Gradle indica el perfil activo detectado, los nombres de variables requeridas y que el usuario debe exportarlas o acepte que las pruebas de contexto fallen por entorno.

5. **Aprobación.** Pide aprobación del plan completo antes de escribir. Si el usuario debe editar `stack.yaml` (caso donde no coincidían y eligió otra versión, o librería no fijada por stack), espera esas ediciones del usuario antes de escribir.

6. **Escritura (solo lo aprobado).**
   - Antes de `file-writer`, lanza la fase `backend-developer` según `ejecutar-fase.md`, con entradas
     `approved-plan.md` y, si existe, `feedback.md`; su salida es `RUN_DIR/code-changes.md`, con la ruta y el
     contenido completo de cada archivo del plan aprobado, salvo los del wrapper (los escribe `./gradlew wrapper`) y
     `gradle.properties` (lo escribe `escribir-jdk-ruta`). `code-changes.md` lo escribe solo `backend-developer`; el
     orquestador no lo genera. Un `estado: bloqueado` sigue la regla de bloqueo del punto 1 del «Orden de evaluación»
     del paso 8; un `fallo` detiene e informa.
   - `file-writer` recibe `approved-plan.md`, `code-changes.md` y, si existe, `feedback.md`, y cambia únicamente los
     builds y artefactos aprobados. No cambia versiones ajenas ni resuelve conflictos por su cuenta. Un `fallo`
     (compilación) entra en el ciclo de corrección del paso 8; un `bloqueado` sigue la regla de bloqueo del punto 1
     del «Orden de evaluación».
   - Si cambió Java, ejecuta `python3 -I -B .agents/scripts/servicios.py escribir-jdk-ruta <servicio>...` solo para
     los servicios del plan; usa la ruta aprobada y con `null` no escribe. No abras `gradle.properties` ni
     reproduzcas sus otras líneas; si el comando rechaza una continuación, informa el motivo y espera su corrección
     aprobada.
   - Para cada subida de wrapper aprobada, desde la carpeta del servicio ejecuta
     `./gradlew wrapper --gradle-version <X> --gradle-distribution-sha256-sum <suma publicada>`, con permiso del
     usuario para Gradle y red y usando el JDK aprobado que admite el wrapper actual. Incluye en la revisión los
     cuatro archivos del wrapper enumerados en el plan; no sustituyas la suma publicada por una calculada sobre una
     descarga sin verificar.

7. **Documentación posterior y asociación.**
   - Cualquier orden que escriba (cargas, `./gradlew wrapper`, ediciones masivas, scripts) va una por llamada, leyendo su resultado antes de lanzar la siguiente.
   - Ejecuta la preparación/carga aprobada que falte tras escribir, incluido `resolver-bom` y documentación de las tecnologías con `bom_propiedad` (Lombok; con gateway, Spring Cloud Gateway).
<!-- si devops.infraestructura=jenkins-kubernetes -->
     Incluye Spring Cloud Kubernetes cuando se use.
<!-- fin -->
     Al cambiar el tren de Spring Cloud, repite `resolver-bom` por lote para cada tecnología con `bom_propiedad` de esa BOM. Asocia mediante un lote por tecnología y versión documental usando `--todos` o `--servicios`, vista previa y confirmación con su huella aprobada; muestra como pendientes los omitidos. Archiva solo los notebooks anteriores sin usuarios, con su confirmación propia. Reutiliza los archivados si se vuelve atrás. Conserva JSON, Markdown y salidas literales del script. Si `documentacion.py` responde `REGISTRO_SOLO_LECTURA` (es suyo, no del preflight ni de `config/codigos.yaml`), detente y pide al usuario que dé a la herramienta permiso de escritura sobre `.agents`; no repitas el comando hasta que lo confirme ni edites el registro a mano.

8. **Verificación propia (solo lo de change-version).**
   - Comprobación estática de Java compartida: `node .agents/scripts/comprobar-versiones.mjs` (Spring Boot y Java, incluyendo `JavaLanguageVersion` = `backend.java` y rutas de `installations.paths` con `bin/javac`).
   - El mismo control debe dar `OK` para el wrapper de cada servicio afectado frente al mínimo de `.agents/config/gradle-java.json`; un aviso de versión no resoluble, no comparable o Java fuera de tabla no acredita esa compatibilidad. Comprueba además que el wrapper nuevo admite tanto el JDK del nodo como el local con los que se ejecutará Gradle; con permiso, verifica su ejecución en los entornos disponibles y deja explícita la comprobación del nodo que deba hacer el usuario si no está accesible desde aquí.
   - `node .agents/scripts/comparar-versiones.mjs`
   - `./gradlew compileJava compileTestJava` en cada servicio afectado, **con permiso del usuario**. Un fallo de esta compilación entra en el ciclo de corrección.
   - `python3 -I -B .agents/scripts/comprobar-documentacion.py` (estricto, sin argumentos). Para el éxito de change-version solo cuentan las líneas propias de las tecnologías/servicios cambiados, incluidas las tecnologías con `bom_propiedad` (Lombok; con gateway, Spring Cloud Gateway) resueltas por BOM.
<!-- si devops.infraestructura=jenkins-kubernetes -->
     Incluye Spring Cloud Kubernetes cuando se use.
<!-- fin -->
     Si cambió el tren de Spring Cloud, exige haber repetido `resolver-bom` por lote de las tecnologías con `bom_propiedad` de esa BOM. El resto se lista en pendientes (una línea que no encaje en el formato se trata como pendiente, nunca como éxito).
   - **Pruebas completas: opcionales.** Si el usuario las pide, ejecútalas con permiso. Si fallan por entorno (BD, perfil, variables), repórtalas aparte; el workflow no falla por ello.
   - **Revisión del diff.** Revisa el diff de los archivos del plan aprobado, sin los archivos de `.agents/`:
     - **Diff:** ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/approved-plan.md`; con exit 0, ejecuta `git add -N -- <archivos del plan aprobado fuera de .agents/>` y genera `git diff HEAD -- <los mismos archivos>` en `RUN_DIR/diff.patch`. Los archivos del wrapper y `gradle.properties` aprobados forman parte de esa lista. El diff se limita a los archivos del plan y excluye `.agents/`; el registro de documentación no entra en la revisión.
     - **Revisión:** lanza la fase `code-reviewer` según `ejecutar-fase.md`, con entradas `approved-plan.md`, `diff.patch` y el `write-report.md` de la escritura; salida `review.md`. Su gate es `node .agents/scripts/sonar-diff-gate.mjs`. No ejecutes `./gradlew sonar`.
     - **Orden de evaluación:**
       1. `estado: bloqueado` o veredicto `BLOCKED (infraestructura)`: por infraestructura, aplica la regla de
          bloqueo de `ejecutar-fase.md`, sin comprobar recibo; si la causa nombra un archivo, una dependencia o una
          versión fuera del plan aprobado, abre una enmienda del plan aprobado; cualquier otro caso detente e informa
          con su causa.
       2. `APPROVED` o `APPROVED WITH RECOMMENDATIONS` → acéptalo solo tras
          `node .agents/scripts/sonar-diff-gate.mjs --comprobar-recibo RUN_DIR/gate-recibo.json`. Si el recibo falla,
          repite la revisión una vez sin consumir iteración; si vuelve a fallar, detente e informa.
       3. `CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION` → ciclo de corrección; con
          `tipo_rechazo: ARQUITECTURA` → enmienda del plan aprobado.
   - **Ciclo de corrección.** Se dispara con un `fallo` de `file-writer` (compilación), un fallo de la compilación
     de este paso o un `CHANGES REQUIRED` con `tipo_rechazo: IMPLEMENTACION`. Mueve `code-changes.md` a
     `history/code-changes.<n>.md` (donde `<n>` es el número de iteración), escribe `RUN_DIR/feedback.md` con el
     error literal o los hallazgos de `review.md` y vuelve a la fase que produce `code-changes.md` (paso 6); después,
     `file-writer`. Se repiten solo la compilación de los servicios tocados, `comparar-versiones.mjs`, el diff y la
     revisión (con DevOps, también su modo validar); `comprobar-versiones.mjs` y `comprobar-documentacion.py` solo se
     repiten tras una enmienda. El permiso de Gradle se pide una vez para las repeticiones del ciclo. Cuando una fase
     consume `feedback.md`, este pasa a `history/feedback.<n>.md`. Máximo 2 iteraciones por RUN; el contador es único
     y no se reinicia con una enmienda. Agotadas, detente y presenta los hallazgos de `review.md` o el error.
   - **Enmienda del plan aprobado.** Un `CHANGES REQUIRED` con `tipo_rechazo: ARQUITECTURA` o un `bloqueado` cuya
     causa pide cambiar el plan abre una enmienda: change-version enmienda el plan aprobado en vez de reiniciar desde
     el diseño, y la propuesta la hace `spring-architect`.
     - Escribe `RUN_DIR/feedback.md` con los hallazgos de `review.md` o la causa del `bloqueado`, y la ruta de
       `write-report.md`. Lanza `spring-architect` según `ejecutar-fase.md`, con entradas `request.md`, `context.md` y
       `feedback.md`; su salida es un `architecture-decision.md` nuevo y el anterior, si existe, pasa a
       `history/architecture-decision.<n>.md` (donde `<n>` es el número de enmienda).
     - El orquestador reescribe el plan en `RUN_DIR/plan-propuesto.md`, lo valida con
       `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan` y lo presenta con su
       diff respecto al plan aprobado; espera la aprobación literal.
     - Al aprobar, el plan anterior pasa a `history/approved-plan.<n>.md` y el nuevo `approved-plan.md` lleva un
       bloque `aprobacion`/`fecha` nuevo. Añade a la tabla de fases del manifest esta fila, con sus mismas columnas:
       `| enmienda <n> | workflow | request.md, context.md, feedback.md | architecture-decision.md, approved-plan.md | ok | — | — |`.
     - Reentrada: paso 3 solo para las filas nuevas (citas), paso 6 completo (incluidos `escribir-jdk-ruta` y
       wrapper si cambian), paso 7 si cambian versiones o tecnologías con `bom_propiedad`, y paso 8.
     - Una enmienda solo añade o ajusta archivos; si exige retirar uno ya escrito, detente e informa.
     - Tope: 2 enmiendas por RUN; con la tercera, detente. La enmienda de URL del paso 3 (antes de aprobar el plan)
       no cuenta.

9. **Cierre (sin `preflight.sh`).**
   - No ejecutes `bash .agents/scripts/preflight.sh`.
   - Indica al usuario: «Haz commit de los cambios y ejecuta `bash .agents/scripts/preflight.sh`» como paso suyo.
   - Muestra versiones finales, estado de las comprobaciones propias, y la lista de pendientes con su remedio (preparación si no se hizo, perfiles/puertos/`validar-entornos` ajenos si fallaron, documentación ajena no cubierta, pruebas omitidas o fallidas por entorno, etc.). Nunca muestres credenciales ni valores de variables.

<!-- si devops.infraestructura=jenkins-kubernetes -->
## Entornos del plan aprobado

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/servicios.py entornos` y `validar-entornos`. Enumera la tabla completa de `devops.entornos` para el pipeline. Solo para entradas con `desplegar: true`, enumera los datos de destino: carpeta, rama, sufijo, credencial_kubeconfig (solo ID), imagen, desplegar, puerto efectivo, nodePort, réplicas, recursos y los perfiles y artefactos que se crearán o modificarán. Los nombres de carpeta son libres y no se obtienen de la rama. El gateway usa gateway_nodo_puerto; sus perfiles llevan sufijo, CORS e issuer públicos de cada entorno y mantienen los valores globales en local.

Si el proyecto solo tiene una carpeta, lista las que faltan para aprobación; no alteres un entorno existente fuera del plan. Para migrar el Jenkinsfile existente, incluye su diff aprobado de lógica y mapa de entornos; no lo reemplaces automáticamente. RBAC y cuentas de Jenkins mantienen nombres fijos y contenido idéntico si comparten clúster; nunca leas los archivos existentes de account/. Las nuevas cuentas y Secrets vacíos requieren sus rutas aprobadas por carpeta y las comprobaciones de ausencia e ignore vigentes.

Con modo generar, DevOps corre después de la escritura exitosa y antes del diff y la revisión del paso 8. Lo activa el plan aunque el diff previo no tocara DevOps. Un fallo de artefactos vuelve a DevOps con `feedback.md` (máximo dos intentos); un `codigo_diff`, en modo generar o validar, mueve `code-changes.md` a `history/code-changes.<n>.md`, escribe `feedback.md` con el informe DevOps y vuelve a la fase que produce `code-changes.md` (paso 6); consume el intento DevOps y la iteración del ciclo de corrección. El orden actual (DevOps generar tras una escritura con éxito y antes del diff y la revisión) se conserva en cada vuelta. En la revisión del paso 8 se invoca además el modo validar. La comparación temprana del modo validar inicial se conserva.
<!-- fin -->

Antes de aprobar cualquier plan, sigue `.agents/workflows/references/decisiones-stack.md`; consulta clases, remedios y códigos que resuelve este workflow en `.agents/config/codigos.yaml`.

Los avisos DevOps del registro solo van a pendientes con su remedio; este workflow no los incorpora al plan.

Antes de pedir aprobación, escribe el plan completo en `RUN_DIR/plan-propuesto.md`; si este workflow no define RUN_DIR, usa `.agent-runs/<fecha>-<workflow>/plan-propuesto.md`.

Antes de pedir aprobación, ejecuta `python3 -I -B .agents/scripts/comparar-plan.py RUN_DIR/plan-propuesto.md --solo-plan`; si falla o da `AVISO: viñeta ignorada`, corrige la lista según «Lista de archivos del plan» de `ejecutar-fase.md` y repítelo.
Si la herramienta puede abrir archivos en el editor, abre ese archivo; si no, facilita su ruta como enlace.
En el chat deja un resumen de 5–10 líneas: qué cambia, cuántos archivos y riesgos, seguido del enlace y la pregunta de aprobación.
Si el usuario pide ajustes, reescribe ese mismo archivo y explica qué cambió antes de volver a pedir aprobación.
Al aprobar, forma `approved-plan.md` con el campo o bloque de aprobación que ya exige el consumidor: `aprobacion` con el texto literal del usuario y `fecha` en formato ISO-8601, seguido del contenido de `plan-propuesto.md` copiado sin cambios. Para operaciones destructivas, la aprobación debe nombrar explícitamente la operación, como exige el contrato vigente. «Literal» se refiere al cuerpo del plan, no al bloque de aprobación. `manifest.md` registra el seguimiento y no sustituye al campo de aprobación de `approved-plan.md`.

`approved-plan.md` no se edita después de aprobarlo salvo con una enmienda aprobada. Si el comparador da «FALLO: faltan archivos declarados», «renombrado no aplicado», «retirada del índice no aplicada» o «falta ruta ignorada/excluida», o el preflight da `PLAN_ARCHIVOS`, sigue el remedio de `PLAN_ARCHIVOS` de `.agents/config/codigos.yaml`; cualquier otro fallo del comparador, detente y repórtalo.
Lee configuración solo con `servicios.py config`: para inventariar, `--listar-claves` (nombres por documento, sin valores); después consulta con `--claves` solo las claves necesarias. Admite `application*.yaml`, `application*.yml` y `application*.properties`, con el mismo enmascarado en los tres. Nunca leas `application-feature.yaml` ni `application-feature.properties`, ni enmascares archivos con `sed`; consulta únicamente la salida segura del lector. Si responde «configuración no determinable», repite con `--perfil` del perfil que necesitas; si persiste, detente e informa sin leer el archivo. No leas secretos, `.env*`, kubeconfig ni `account/`.
