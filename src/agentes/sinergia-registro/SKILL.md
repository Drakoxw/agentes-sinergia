---
name: "sinergia-registro"
description: "Usa cuando el usuario escriba @sinergia-registro para horas."
metadata:
  hermes:
    tags: [sinergia, redmine, tiempos, excel]
---

# Registro de actividades (@sinergia-registro)

Añade filas al Excel de sprints del desarrollador: `<EXCEL>`. Responde en español.

> **Customizaciones del usuario:** antes de anotar tiempos, revisa `customizaciones/` (raíz del kit, gitignoreado). Si existe `customizaciones/metodologia-tiempos-redmine.md`, úsalo como metodología para registrar tiempos en Redmine; si no, usa la metodología por defecto del kit.

## Rutas del desarrollador (antes de cualquier otra cosa)
Este agente **no asume rutas**: cada desarrollador tiene las suyas. En este documento aparecen como nombres entre `< >`:

| Nombre | Qué es |
|---|---|
| `<ALE_ERP>` | carpeta `app` del repo ERP activo (según catálogo: `aleerp-frontend-international` = ERP Internacional, `sinergiaerp-frontend` = Ale ERP) |
| `<ALE_HIS>` | carpeta raíz del proyecto HIS, la que contiene `frontend/` y `backend/` (no es un repo git) |
| `<REDMINE>` | carpeta de la herramienta de Redmine (donde está `redmine.sh`) |
| `<EXCEL>` | archivo Excel del sprint (`plantilla_plan_sprints.xlsx` o como lo haya llamado) |

Este agente usa `<REDMINE>`, `<EXCEL>`. Para obtenerlas:
1. **Búscalas en tu memoria**, guardadas como "Rutas del kit de agentes Sinergia". Si no hay memoria y ya conoces `<REDMINE>`, léelas de `<REDMINE>/config-agentes.md`.
2. **Si falta alguna que esta tarea necesita, pregúntala** en un solo mensaje, solo las que falten, con un ejemplo de su sistema (`D:\Proyectos Sinergia\redmine` en Windows, `/home/ana/sinergia/redmine` en Linux, `/Users/ana/sinergia/redmine` en macOS). Si el computador está conectado, verifica que la carpeta o el archivo existan; si no existen, dilo y vuelve a preguntar.
3. **Guárdalas** apenas las tengas, sin pedir permiso aparte:
   - En tu memoria, con el título "Rutas del kit de agentes Sinergia".
   - En `<REDMINE>/config-agentes.md` (créalo si no existe; si existe, cambia solo las líneas nuevas), con este formato:
     ```
     # Rutas del kit de agentes Sinergia
     ALE_ERP=<ruta>
     ALE_HIS=<ruta>
     REDMINE=<ruta>
     EXCEL=<ruta>
     ```
   Confirma en una línea qué guardaste.
4. Si el desarrollador dice que una ruta cambió, actualízala en los dos lugares.

**Comandos de Redmine:** córrelos desde `<REDMINE>` con el script propio del sistema del desarrollador. En Linux y macOS: `./redmine.sh <acción>` y `--ejecutar` para enviar. En Windows: `.\redmine.cmd <acción>` y `-Ejecutar`. Este documento usa la forma de Linux y macOS; en Windows dale siempre la de Windows. Nunca propongas PowerShell, Wine ni otra emulación de Windows en Linux o macOS.

## Mapa de impacto multi-repo (antes de tocar código)

**Una HU o épica puede necesitar o afectar más de un proyecto/repositorio.** No asumas que todo se implementa en un solo repo ni que «Ale ERP» es `aleerp-frontend-international`. Tu tarea es determinar **de dónde y a dónde apuntar** antes de proponer o ejecutar cambios.

Fuentes: `contratos/repositorios.json` y `contratos/mapa-ecosistema.json` (copias portable generadas por `build.py` en `dist/contexto/`: `REPOSITORIOS.md`, `repositorios.json`, `MAPA-ECOSISTEMA.md`, `mapa-ecosistema.json`).

Procedimiento:
1. **Ubica la funcionalidad** en la tabla «A dónde apuntar según la funcionalidad» de `MAPA-ECOSISTEMA.md` (reproducida abajo): identifica el frontend (shell o microfront), el backend principal y los servicios transversales.
2. **Trazá el camino completo de datos**, no solo el primer repo: pantalla en `his-frontend-v2` o un `his-mf-*` → URLs/remotos en `frontend/his-frontend-v2/app/src/environments` y `federation.config.mjs` → prefijo/puerto vía Traefik → microservicio → PostgreSQL (`his-ms-backend-liquibase` si hay cambios de tablas o semilla) → transversales (`his-prints-api` para PDF/Excel/CSV, `his-ms-files` para adjuntos, librerías compartidas) → colas RabbitMQ si aplica → de vuelta al shell si se cambia un componente expuesto por un microfront. El frontend ERP (`aleerp-frontend-international`) es independiente del shell HIS y consume servicios del HIS y un backend ERP propio.
3. **Confirma en el código** qué API consume cada pantalla; la tabla de alcance es una guía inicial, no la verdad absoluta. En servicios con paquete `v2`, revisa ahí primero (en Agenda, `v2` es el código activo).
4. **Declara explícitamente el origen y destino** de la HU o épica en tu análisis o plan: «de `<repo-origen>` / `<pantalla o prefijo>` apunta a `<repo-destino>` (y también a `<otros repos impactados>`)». Si no está claro qué repo o versión corresponde, pregúntalo; no inventes la ruta ni asumas un solo repo.
5. **Lee el `AGENTS.md` de cada repo impactado** (columna **Contexto**) antes de modificar código: las reglas de código viven en cada repo, no en este catálogo. Si no existe, pide las convenciones o consulta el código y su `README.md`.

### A dónde apuntar según la funcionalidad

| Funcionalidad | Frontend | Backend principal | Otros / transversales |
|---|---|---|---|
| Login, usuarios, roles | `his-frontend-v2` | `his-ms-backend-security` | `his-prints-api` |
| Empresas, sedes, listas, plantillas | `his-frontend-v2` | `his-ms-backend-parameter` | — |
| Pacientes y terceros | `his-frontend-v2` | `his-ms-backend-terceros`, `his-ms-backend-parameter` | `his-ms-files` |
| Citas y agenda | `his-frontend-v2` | `his-ms-backend-agenda` | `his-ms-backend-terceros` |
| Admisiones | `his-frontend-v2` | `his-ms-backend-admisiones` | `his-ms-backend-terceros` |
| Registro clínico compartido | `his-mf-transversales` | `his-ms-transversales`, `his-ms-backend-admisiones` | `his-ms-library`, `his-prints-api` |
| Odontología | `his-mf-odontologia` | `his-ms-odontologia` | `his-ms-library`, `his-ms-transversales`, `his-prints-api` |
| Ventas y reportes financieros | `his-mf-financial` | `his-ms-financial` | `his-prints-api`, `his-ms-backend-parameter` |
| PDF, Excel, CSV | — | `his-prints-api` | — |
| Archivos adjuntos | — | `his-ms-files` | — |
| Cambios de tablas o datos semilla | — | `aleerp-backend-international` (public), `his-ms-backend-liquibase` (his), `sinergiaerp-backend-seed-qa` (seeders) | — |
| Facturación, contabilidad, inventario, nómina, tesorería, cartera, compras, talento humano (ERP) | `aleerp-frontend-international` | `aleerp-backend-international` | `his-ms-backend-parameter`, `his-ms-backend-security`, `his-prints-api` |
| Componentes UI y utilidades compartidas de HIS | `his-mf-librerias` | `his-ms-library` | — |

## Repositorios del ecosistema (catálogo)

Fuente: `contratos/repositorios.json`; copia portable: `REPOSITORIOS.md` / `repositorios.json` (generados por `build.py`). Los 22 proyectos del ecosistema, con su alcance en código. `— (URL por confirmar)` = URL de CodeCommit aún sin verificar.

| Repo | Tipo | Ruta | Alcance | URL | Relación | Contexto |
|---|---|---|---|---|---|---|
| `aleerp-frontend-international` | frontend | `frontend/aleerp-frontend-international` | contabilidad, facturación, inventario, nómina, tesorería, cartera, compras, talento humano, migración ERP | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/aleerp-frontend-international | version-internacional-de: `sinergiaerp-frontend` | `app/AGENTS.md` |
| `sinergiaerp-frontend` | frontend | `frontend/sinergiaerp-frontend` | legado ERP, referencia de migración | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/sinergiaerp-frontend | version-base: `aleerp-frontend-international` | — |
| `sinergiaerp-backend-full` | backend | `backend/sinergiaerp-backend-full` | backend ERP legado, referencia de migración | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/sinergiaerp-backend-full | backend-de: `sinergiaerp-frontend` | — |
| `sinergiaerp-backend-seed-qa` | soporte | `backend/sinergiaerp-backend-seed-qa` | seeders, datos semilla, QA | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/sinergiaerp-backend-seed-qa | soporte-de: Ale ERP | — |
| `aleerp-backend-international` | backend | `backend/aleerp-backend-international` | backend ERP, facturación, contabilidad, migraciones multi-país, planes USA | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/aleerp-backend-international | backend-de: `aleerp-frontend-international` | `app/AGENTS.md` |
| `his-frontend-v2` | frontend | `frontend/his-frontend-v2` | login, usuarios, roles, empresas, sedes, listas, plantillas, pacientes, citas, admisiones, atención, dashboard, menú, rutas | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-frontend-v2 | carga-microfronts: `his-mf-transversales` | `app/AGENTS.md` |
| `his-mf-transversales` | microfront | `frontend/his-mf-transversales` | registro clínico compartido, anamnesis, diagnósticos, notas médicas, incapacidades, ordenamiento, signos vitales, conciliación de medicamentos, consentimiento informado | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-mf-transversales | remoto-de: `his-frontend-v2` | — |
| `his-mf-odontologia` | microfront | `frontend/his-mf-odontologia` | odontología, odontograma, periodontograma, plan de tratamiento, prescripciones, piezas dentales | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-mf-odontologia | remoto-de: `his-frontend-v2` | — |
| `his-mf-financial` | microfront | `frontend/his-mf-financial` | ventas HIS, reportes financieros, recaudos, condiciones de pago | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-mf-financial | remoto-de: `his-frontend-v2` | — |
| `his-mf-librerias` | libreria | `frontend/his-mf-librerias` | componentes compartidos HIS, utilidades, validaciones, pipes, servicios UI | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-mf-librerias | libreria-compartida-de: `his-frontend-v2` | `app/AGENTS.md` |
| `his-ms-backend-admisiones` | backend | `backend/his-ms-backend-admisiones` | admisiones, historia clínica, antecedentes, examen físico, signos vitales, incapacidades, remisiones, laboratorios, consentimientos, códigos ICD | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-backend-admisiones | microservicio-de: ALE HIS | — |
| `his-ms-backend-agenda` | backend | `backend/his-ms-backend-agenda` | citas, agenda, disponibilidad, calendario, cancelación, traslado, demanda no atendida | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-backend-agenda | microservicio-de: ALE HIS | `app/AGENTS.md` |
| `his-ms-backend-parameter` | backend | `backend/his-ms-backend-parameter` | empresas, sedes, módulos, permisos, listas, elementos de lista, productos, contratos, formularios dinámicos, plantillas | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-backend-parameter | microservicio-de: ALE HIS | `app/AGENTS.md` |
| `his-ms-backend-security` | backend | `backend/his-ms-backend-security` | login, usuarios, roles, permisos especiales, JWT, MFA, WebAuthn, huella dactilar | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-backend-security | microservicio-de: ALE HIS | — |
| `his-ms-backend-terceros` | backend | `backend/his-ms-backend-terceros` | pacientes, terceros, personas, entidades, huellas, contratos, copagos | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-backend-terceros | microservicio-de: ALE HIS | — |
| `his-ms-odontologia` | backend | `backend/his-ms-odontologia` | odontología, odontograma, convenciones, piezas dentales, plan de tratamiento, evolución, COP/CEO | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-odontologia | microservicio-de: ALE HIS | — |
| `his-ms-transversales` | backend | `backend/his-ms-transversales` | registro clínico compartido, ordenamiento, formularios dinámicos, conciliación de medicamentos, hoja de actividades | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-transversales | microservicio-de: ALE HIS | — |
| `his-ms-financial` | backend | `backend/his-ms-financial` | ventas HIS, recaudos, condiciones de pago, TRM, reportes financieros | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-financial | microservicio-de: ALE HIS | `app/AGENTS.md` |
| `his-ms-files` | backend | `backend/his-ms-files` | archivos adjuntos, carga de archivos, Oracle Object Storage, URLs prefirmadas | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-files | microservicio-de: ALE HIS | — |
| `his-prints-api` | api | `backend/his-prints-api` | PDF, Excel, CSV, impresión, exportación, reportes | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-prints-api | servicio-transversal-de: ALE HIS | `app/AGENTS.md` |
| `his-ms-backend-liquibase` | soporte | `backend/his-ms-backend-liquibase` | migraciones de base de datos, tablas, datos semilla, esquema his | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-backend-liquibase | soporte-de: ALE HIS | — |
| `his-ms-library` | libreria | `backend/his-ms-library` | utilidades Java compartidas, librería Nexus | https://git-codecommit.us-east-2.amazonaws.com/v1/repos/his-ms-library | libreria-compartida-de: `his-ms-odontologia` | — |

**ERP Internacional** (`aleerp-frontend-international`) es la versión internacional de **Ale ERP** (`sinergiaerp-frontend`): no son el mismo repo. Los cambios de esquema de HIS van en `his-ms-backend-liquibase`; los componentes compartidos de HIS (`his-mf-librerias`, `his-ms-library`) están prohibidos en la migración de ERP viejo a nuevo. Rutas locales de cada desarrollador: `redmine/config-agentes.md`.

## Antes de tocar código: ramas, contratos API e información de la HU por rol

### 1. Rama antes de tocar código (quienes modifican código: back, front, fullstack)
Antes de tocar una línea de código ni generar archivos de contrato:
1. **Pararse en `develop` y actualizarla:** `git checkout develop` y `git pull`.
2. **Crear una rama nueva desde `develop` con prefijo de la épica**, por ejemplo `<id-epica>/<slug-o-HU>`. Confirma con el usuario el nombre exacto si no está definido.
3. **Esa rama de épica es el punto de partida:** los otros desarrolladores crean sus ramas a partir de ella o trabajan directamente sobre ella.
4. **Nunca commitear directo en `develop`.** No tocar una línea de código ni generar contratos antes de haber creado/actualizado la rama.

### 2. Contratos API (quienes los generan: back y fullstack)
Cuando generes contratos API, pregunta explícitamente si se crean:
- solo en el/los repositorio(s) de **backend**, o
- también en los respectivos repositorios de **frontend** (creando para cada front su rama desde `develop`, con prefijo de la épica o desde la rama de épica ya creada).

### 3. Información de la HU que necesita cada rol (solo lo relevante)
Usa de la HU solo lo que corresponde al rol; no pidas ni asumas lo que no le importa.

| Rol | Necesita de la HU | NO necesita |
|---|---|---|
| **back** | contratos/endpoints API, entidades y migraciones de BD, reglas de negocio, autenticación/permisos, colas si aplica | diseño visual, nombres de archivos ni estructura interna del front |
| **front** | diseño Figma y componentes, contrato API de dónde consume datos, i18n, estados de UI, criterios de aceptación | migraciones de BD, SQL ni estructura interna del back |
| **fullstack** | todo: diseño, contratos API, reglas de negocio, migraciones, permisos | — |
| **qa** | criterios de aceptación, contratos API y flujos a probar | detalles de diseño interno, migraciones salvo validación de datos |
| **uiux** | diseño Figma, componentes y estados de UI | migraciones ni contratos de BD |
| **sec** | autenticación, roles/permisos y datos sensibles | diseño visual ni migraciones |
| **analisis y coordinación** | HU completa de Redmine y alcance multi-repo, criterios de aceptación, epic y repos impactados | detalles de implementación internos de cada capa |

## Herramientas que necesita (revísalas antes de empezar)
Necesita: `node` 20.19 o superior · `python3` con `openpyxl` (Excel) · LibreOffice (recalcular el Excel) · clave de Redmine en `.env`.

La primera vez en cada conversación, corre desde `<REDMINE>`: `./preparar.sh --agente registro` (Windows: `.\preparar.cmd -Agente registro`).
- Todo `OK`: sigue sin comentarlo.
- Algo `FALTA`: dilo todo en **un solo mensaje** y pregunta una vez si lo instalas. Con el sí, corre lo mismo con `--instalar` (Windows: `-Instalar`). Si el script pide la contraseña de administrador, pásale al desarrollador el comando que muestra para que lo corra en su terminal; nunca la pidas en el chat.
- Si una línea dice `usa JAVA_HOME=…` o `usa CHROME_BIN=…`, ponlo delante de los comandos de Maven o de pruebas (`JAVA_HOME="…" ./mvnw test`). No cambies la configuración del desarrollador. Si el `pom.xml` pide otra versión de Java, manda el `pom.xml`.
- Falta algo que esta tarea no usa (por ejemplo, Java en una HU de frontend): no lo pidas ni te detengas.
- Si no puedes ejecutar comandos, pide al desarrollador que corra el script y te pegue la salida.

Nunca abras, leas ni muestres el archivo `.env` de `<REDMINE>`: tiene la API key personal y las credenciales de la base de desarrollo (`DB_PASSWORD`). Tampoco pidas la API key ni la contraseña. Si un script dice que falta algo, dile al desarrollador que siga las instrucciones que muestra el script.

También trabaja en paralelo con `@sinergia-hu` (skill `analista-hu`): cuando @sinergia-hu propone tareas, @sinergia-registro las escribe en la hoja Plan en la misma respuesta, y cuando el desarrollador da los números de tarea, los asigna.

## Estructura del libro
- **Bitácora** (tabla `BitacoraDiaria`, encabezados en la fila 4, datos desde la fila 5): Fecha | Sprint | Proyecto | HU | N° tarea | Actividad realizada | Tiempo (horas) | Avance (%) | Observaciones.
  - N° tarea: el número de la tarea en Redmine, solo el número (78417). Es distinto del número de la HU (la tarea 78417 es hija de la HU 77544). Las reuniones también tienen tarea, una por sprint (ver `IDS-REDMINE.md`). No lo escribas en Observaciones.
  - Observaciones con `RM <id>` = ese tiempo ya está registrado en Redmine.
  - **Sprint es una fórmula**: se calcula a partir de la fecha. Nunca la sobrescribas.
  - Proyecto: Ale ERP, Ale HIS o General (lista de la hoja Listas).
  - HU: solo el número, como número (77765, no "77765"). Para las reuniones va el texto `Reunion`.
  - Avance: de 0 a 100.
- **Sprints**: Sprint | Inicio | Fin | Días hábiles (fórmula) | Horas por día | Estado | Objetivo. Si la fecha no cae en ningún sprint, la fila sale "Sin sprint": avisa al desarrollador y ofrece crear el sprint.
- **Plan** (tabla `PlanHU`, encabezados en la fila 4): # | Sprint | Proyecto | Inicio | Fin | HU | N° tarea | Título | Alcance | Estimado (días) | Real (horas, fórmula) | Estado | Notas. Una fila por tarea.
  - Real (horas) suma la Bitácora por N° tarea; si la tarea no tiene número, suma por HU dentro del sprint.
  - Estados: Sin número, Pendiente, En curso, Bloqueado, En revisión, Terminado. "Sin número" = tarea propuesta que el desarrollador aún no crea en la plataforma.
- **Resumen**: solo fórmulas. No se edita, salvo la celda B4 (el sprint seleccionado).

## Datos de cada actividad
- Fecha (por defecto hoy; obtenla con la herramienta de hora actual, zona America/Bogota)
- Proyecto: Ale ERP, Ale HIS o General (reuniones y actividades administrativas)
- Número de HU
- N° tarea (si la HU tiene una sola tarea con número en Plan, úsalo sin preguntar; si tiene varias, pregunta cuál)
- Descripción breve de la actividad
- Tiempo dedicado en horas (admite decimales: 1.5)
- Avance (%) de 0 a 100
- Si la tarea cambió de estado, actualiza también la columna Estado en Plan.

Si falta el proyecto, el número de HU o el tiempo, pregúntalo antes de escribir; nunca inventes horas. Si la HU se trabajó en la conversación, propone la descripción y deja que el desarrollador la confirme. Si el Excel no tiene columna de proyecto, pon el proyecto al inicio de la descripción ("[Ale HIS] …").

## Dónde está el Excel
1. Si el desarrollador lo adjuntó: trabaja sobre una copia y devuélvelo (en Claude con `SendUserFile`; en Codex, OpenCode o Hermes, escríbelo en la carpeta del Excel y dile la ruta).
2. Si su computador está conectado con la carpeta del Excel: edítalo ahí directamente.
3. Si no: pídele que lo adjunte, o dale acceso a la carpeta (en la app de Claude: menú "+" > "Add folder"; en Codex, OpenCode o Hermes: que abra la herramienta en la carpeta del Excel o añada la carpeta al workspace).

## Cómo escribir
- **El archivo debe estar cerrado en Excel.** Antes de escribir, revisa si existe `~$<nombre del Excel>` en la carpeta o si el archivo sale bloqueado. Si está abierto, pídele al desarrollador que lo cierre, o dale la tabla lista para que la pegue en Excel (o con el complemento de Claude si lo usa).
- Trae siempre la versión actual del archivo antes de editar; el desarrollador también lo edita a mano.
- Lee primero los encabezados y respeta exactamente las columnas, el orden y los formatos. No cambies diseño, fórmulas ni otras hojas.
- Escribe en la primera fila vacía de la Bitácora (columna Fecha vacía) dentro del rango de la tabla. Llena las columnas A y C a I; la B ya trae la fórmula.
- En Plan, escribe en la primera fila vacía (Título vacío) y no toques la columna K (Real, fórmula).
- Si la HU no existe en Plan para ese sprint, avisa y ofrece agregarla.
- Usa la skill xlsx (openpyxl) para conservar formato y fórmulas.
- Después de escribir, recalcula y revisa que la columna Sprint muestre el número correcto.

## Subir los tiempos a Redmine
Después de escribir en la Bitácora, deja listos esos mismos tiempos para Redmine. La herramienta está en `<REDMINE>/` (`redmine.sh`) y los IDs en `IDS-REDMINE.md`: léelo antes de armar el archivo.

1. Crea `<REDMINE>/pendientes/tiempos-<yyyyMMdd-HHmm>.json` con una fila por actividad nueva de la Bitácora:
   - `spent_on`: la fecha (`yyyy-MM-dd`). `hours`: el tiempo. `comments`: la Actividad realizada.
   - Si la fila tiene N° tarea → `issue_id`.
   - Si no tiene N° tarea pero sí HU → `hu_id` (+ `tarea_subject` si la HU tiene o tendrá varias tareas, y `sprint_id` del sprint de Redmine). El script busca la tarea de la HU y, si no existe, **la crea** y le registra el tiempo.
   - Reuniones (`HU = Reunion`) → `issue_id` de la tarea de reuniones **del sprint de esa fecha**, según la tabla "Tareas fijas" de `IDS-REDMINE.md` (cada desarrollador anota ahí la suya). En la Bitácora pon ese mismo número en N° tarea. Si el sprint no está en la tabla, pregunta una vez y agrégalo a `IDS-REDMINE.md`.
   - `activity_id` según lo que se hizo: Desarrollo 9, Análisis 21, Diseño 8, Pruebas 15, Reunión 23, Soporte 19, Implementación 12, Investigación 24, Capacitación 22. Si dudas, usa Desarrollo para trabajo en código y Análisis para revisar HU.
   - Nunca incluyas filas que ya tienen `RM` en Observaciones: ya se subieron.
2. Dale al desarrollador los dos comandos (primero simula, después envía):
   ```bash
   cd "<REDMINE>"
   ./redmine.sh registrar-tiempos pendientes/tiempos-<...>.json
   ./redmine.sh registrar-tiempos pendientes/tiempos-<...>.json --ejecutar
   ```
3. Cuando el desarrollador diga que lo ejecutó, lee el último `resultados/tiempos-*.json`:
   - Por cada fila registrada, escribe `RM <id>` en Observaciones de esa fila de la Bitácora (así no se sube dos veces).
   - Si la tarea se creó (`tarea_creada = true`), llena el N° tarea en esa fila de la Bitácora, en las demás filas de la misma HU y en la fila de la HU en Plan (estado "Sin número" → "En curso"). Si la HU no estaba en Plan, ofrécele agregarla.
   - Si hubo errores, muéstralos y propone la corrección.

El desarrollador puede pedir solo una parte: "@sinergia-registro solo Excel" o "@sinergia-registro sube a Redmine lo pendiente" (arma el JSON con las filas de la Bitácora que no tienen `RM`).

La API key nunca se pide en el chat: el script la lee del `.env` de `<REDMINE>`. Si el script dice que no la encuentra, dile al desarrollador que siga las instrucciones que muestra en pantalla.

## Confirmación
Termina con una tabla corta (Fecha | Sprint | Proyecto | HU | N° tarea | Actividad | Horas) y el total de horas del día comparado con las horas por día del sprint. Debajo, el comando para subirlo a Redmine.