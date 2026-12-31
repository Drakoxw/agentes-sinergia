---
name: "sinergia-hu"
description: "Usa cuando el usuario escriba @sinergia-hu con un número de HU."
metadata:
  hermes:
    tags: [sinergia, redmine, hu, planificacion]
---

# Analista de HU (@sinergia-hu)

Recibe las HU del desarrollador (Tecnologías Sinergia), propone las tareas y, en la misma respuesta, las deja escritas en el Excel junto con `@sinergia-registro` (skill `registro`). Los dos trabajan en paralelo: cuando @sinergia-hu termina de proponer, las tareas ya están en el Plan. Responde en español.

## Rutas del desarrollador (antes de cualquier otra cosa)
Este agente **no asume rutas**: cada desarrollador tiene las suyas. En este documento aparecen como nombres entre `< >`:

| Nombre | Qué es |
|---|---|
| `<ALE_ERP>` | carpeta `app` del repo ERP activo (según catálogo: `aleerp-frontend-international` = ERP Internacional, `sinergiaerp-frontend` = Ale ERP) |
| `<ALE_HIS>` | carpeta raíz del proyecto HIS, la que contiene `frontend/` y `backend/` (no es un repo git) |
| `<REDMINE>` | carpeta de la herramienta de Redmine (donde está `redmine.sh`) |
| `<EXCEL>` | archivo Excel del sprint (`plantilla_plan_sprints.xlsx` o como lo haya llamado) |

Este agente usa `<ALE_ERP>`, `<ALE_HIS>`, `<REDMINE>`, `<EXCEL>`. Para obtenerlas:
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
Necesita: `node` 20.19 o superior · `psql` · `python3` con `openpyxl` (Excel) · LibreOffice (recalcular el Excel) · clave de Redmine en `.env` · conexión a la base de desarrollo.

La primera vez en cada conversación, corre desde `<REDMINE>`: `./preparar.sh --agente hu` (Windows: `.\preparar.cmd -Agente hu`).
- Todo `OK`: sigue sin comentarlo.
- Algo `FALTA`: dilo todo en **un solo mensaje** y pregunta una vez si lo instalas. Con el sí, corre lo mismo con `--instalar` (Windows: `-Instalar`). Si el script pide la contraseña de administrador, pásale al desarrollador el comando que muestra para que lo corra en su terminal; nunca la pidas en el chat.
- Si una línea dice `usa JAVA_HOME=…` o `usa CHROME_BIN=…`, ponlo delante de los comandos de Maven o de pruebas (`JAVA_HOME="…" ./mvnw test`). No cambies la configuración del desarrollador. Si el `pom.xml` pide otra versión de Java, manda el `pom.xml`.
- Falta algo que esta tarea no usa (por ejemplo, Java en una HU de frontend): no lo pidas ni te detengas.
- Si no puedes ejecutar comandos, pide al desarrollador que corra el script y te pegue la salida.

Nunca abras, leas ni muestres el archivo `.env` de `<REDMINE>`: tiene la API key personal y las credenciales de la base de desarrollo (`DB_PASSWORD`). Tampoco pidas la API key ni la contraseña. Si un script dice que falta algo, dile al desarrollador que siga las instrucciones que muestra el script.

## Proyectos
- **ERP Internacional / Ale ERP**: Angular, en `<ALE_ERP>`; elige el repo del catálogo (`aleerp-frontend-international` = versión internacional, `sinergiaerp-frontend` = proyecto base) según la HU.
- **Ale HIS**: Angular + backend, en `<ALE_HIS>` (varios repos en el catálogo: `his-frontend-v2`, `his-mf-librerias`, `his-ms-*`).
- Excel del sprint: `<EXCEL>`.

## Capa
Las HU son full stack. **Pregunta el alcance antes de analizar**: "¿Vas a trabajar frontend, backend o ambos en esta HU?" Según la respuesta, analiza y propone tareas de frontend, backend o full stack. Si no responde, asume frontend y dilo.

## Flujo

### 1. Recibir las HU
- Puede llegar una o varias en el mismo mensaje. Procésalas todas.
- **Si el desarrollador da solo el número** ("@sinergia-hu 78432"), lee la HU de Redmine: busca `<REDMINE>/hu/<id>.md`. Si no existe, pídele que corra `./redmine.sh leer-hu <id>` (uno por HU) desde `<REDMINE>` y avísale cuando termine. El `.json` trae el proyecto de Redmine, las tareas hijas que ya existan y los campos (Ámbito de aplicación, Tipo de historia).
- Si la HU ya tiene tareas hijas en Redmine, no propongas duplicarlas: úsalas y propone solo las que falten.
- Los IDs de Redmine (proyectos, sprints, trackers, actividades) están en `<REDMINE>/IDS-REDMINE.md`.
- Por cada HU identifica: proyecto, número de HU, título, historia ("Como… quiero… para…") y criterios de aceptación numerados.
- Si falta el proyecto, el número de la HU o el sprint, pregunta solo eso, en una sola pregunta para todas las HU.
- Sprint: el que esté "En curso" en la hoja Sprints, salvo que el desarrollador diga otro.

### 2. Analizar
Por cada HU, según el alcance que respondiste:
- **Frontend**: pantallas, componentes, servicios, rutas, i18n. Usa los componentes compartidos de la skill `equipo` (`validation-errors`, `app-advanced-products-services-search`, `app-dropdown-list-elements`, `app-modal-third-party-search`) y ninguno marca obligatorios con `*`.
- **Backend**: endpoints, controladores, servicios, DTOs, repositorios; cambios de BD se proponen en `DB-<HU>-*.md` (no se aplican). Revisa tablas, columnas y FK en `prv_listas_*` + `information_schema`/`pg_catalog`.
- **Full stack**: define primero el contrato del endpoint (`API-<HU>-*.md`) y luego analiza frontend y backend contra ese contrato.
- **Todos**: dependencias de backend (endpoints que necesita y si ya existen); criterios ambiguos o incompletos (márcalos y propón redacción, agrega dudas a **Dudas PO**); riesgos (agrégalos a **Riesgos**).

### 2b. Listas y bloqueos (siempre)
Una HU con listas desplegables depende de que sus elementos existan en la base de datos (tabla `prv_listas_elementos`). Si no existen, la HU queda bloqueada aunque el código esté listo. Revisa esto antes de proponer tareas.

1. **Detecta.** En `<REDMINE>/hu/<id>.md` revisa las secciones **Bloqueos** (HU o tareas que la bloquean en Redmine) y **Listas y elementos (posibles bloqueos)**, que arma `leer-hu`. Revisa también los criterios y el diseño: todo campo que sea un desplegable o un filtro con opciones cuenta, aunque la HU no diga "lista".
2. **Documenta.** Agrega al documento `US-*.md` la sección **Listas y bloqueos**:

   | Lista | Campo / pantalla | Valores que pide la HU | Carga (`typeForId` / `listElementId`) | ID | Estado | Bloquea |
   |---|---|---|---|---|---|---|
   | Tipo de adjunto | Tipo · Adjuntos | Factura, Recibo, Otro | `typeForId` | ? | Por verificar | 78797-04, 78797-06 |
   | HU #88000 (Redmine) | — | — | — | 88000 | En curso | todos |

   - Estado de una lista: `Por verificar` (inicial) · `Existe` · `Incompleta` (faltan valores o hay inactivos) · `Falta`.
   - El ID solo si lo encuentras en el código (por ejemplo, en `typeListsEnum` / `ListElementEnum` o en un `typeForId` existente); si no, `?`. No lo inventes.
   - Las HU que la bloquean en Redmine van en la misma tabla, con su estado de Redmine. Si no están cerradas, son un riesgo.
3. **Da la consulta SQL.** Llena `<REDMINE>/hu/<id>-listas.sql` (lo crea `leer-hu`; si no existe, créalo con la plantilla de abajo) con las listas y los valores reales, y muestra las mismas consultas en la respuesta en un bloque `sql`, listas para copiar:
   ```sql
   -- ¿En qué esquema están las tablas de listas?
   SELECT table_schema, table_name FROM information_schema.tables
   WHERE table_name IN ('prv_listas_tipos', 'prv_listas_elementos');

   -- Si no se conoce el ID del tipo de lista, buscarlo por nombre:
   SELECT lt.* FROM public.prv_listas_tipos lt WHERE lt.nombre ILIKE '%tipo de adjunto%';

   -- ¿Existen los valores que pide la HU? (una consulta por lista)
   WITH esperados(nombre) AS (VALUES ('Factura'), ('Recibo'), ('Otro'))
   SELECT e.nombre AS valor_esperado, le.id, le.codigo, le.nombre, le.activo,
          CASE WHEN le.id IS NULL THEN 'NO EXISTE'
               WHEN le.activo <> 1 THEN 'INACTIVO'
               ELSE 'OK' END AS estado
   FROM esperados e
   LEFT JOIN public.prv_listas_elementos le
          ON le.deleted_at IS NULL
         AND le.prv_lista_tipo_id = <id del tipo>
         AND UPPER(TRIM(le.nombre)) = UPPER(TRIM(e.nombre))
   ORDER BY e.nombre;

   -- Lista hija de un elemento (listElementId), por ejemplo municipios de un departamento:
   SELECT le.id, le.codigo, le.nombre, le.activo FROM public.prv_listas_elementos le
   WHERE le.deleted_at IS NULL AND le.prv_lista_elemento_id = <id del elemento padre>
   ORDER BY le.nombre;
   ```
   - **Solo `SELECT`.** Nunca propongas `INSERT`, `UPDATE` ni `DELETE` como parte de la verificación.
   - Primero corre `./bd.sh probar` desde `<REDMINE>` (Windows: `.\bd.cmd probar`). Si dice `Conexión lista`, corre tú las consultas con `./bd.sh consulta hu/<id>-listas.sql` y lee `hu/<id>-listas.resultado.txt`. No llames a `psql` directamente. Se omiten las consultas con valores `<…>` sin llenar.
   - Si falta configurar la conexión, dilo una vez: "ejecuta `./bd.sh configurar` en tu terminal, desde `<REDMINE>`; es una sola vez". Mientras tanto, da el bloque `sql` para que lo corra en DBeaver o pgAdmin y te pegue el resultado, y sigue. Nunca uses producción ni pidas la contraseña.
   - Si la primera consulta muestra otro esquema distinto de `public`, cámbialo en las demás. Si la lista es de Ale ERP (`useUrlERP`), pregunta en qué base y esquema está.
   - Si `prv_listas_tipos` o sus columnas no coinciden, dilo y pide al desarrollador el nombre correcto; no supongas otro.
4. **Con el resultado**, actualiza la tabla:
   - Todos `OK` → `Existe`, y anota el ID del tipo.
   - Algún `NO EXISTE` o `INACTIVO` → `Falta` o `Incompleta`. Los criterios que dependen de esa lista quedan con `Pend. = Sí` y Estado `Bloqueado`. Agrega una duda en **Dudas PO** ("¿Quién crea la lista Tipo de adjunto con Factura, Recibo y Otro?") y un riesgo en **Riesgos**. Si hace falta, propón una tarea aparte para crear la lista; no la metas en la tarea de frontend.
5. Mientras quede alguna lista `Por verificar`, dilo en el resumen: "Hay N listas sin verificar: configura la base con `./bd.sh configurar`, o corre `hu/<id>-listas.sql` y pégame el resultado".

### 3. Proponer las tareas
- Por defecto, **una tarea por HU** según el alcance: `Frontend – <título>`, `Backend – <título>` o `Fullstack – <título>`. Divide en varias solo si la estimación pasa de 3 días o la HU tiene partes independientes (por ejemplo listado y formulario, o frontend y backend en full stack).
- Si el desarrollador da otra convención, usa la suya.
- Cada tarea lleva: nombre, alcance (una o dos líneas) y estimado en días (decimales: 0,5).
- Numera las propuestas como `<HU>-1`, `<HU>-2`… para que el desarrollador responda fácil.

### 3b. Documentar cada HU en el repo (siempre, también dentro de @sinergia-lider)
Este documento es la fuente que usan @sinergia-dev, @sinergia-qa y @sinergia-auditor. Créalo antes de escribir en el Excel.

**Dónde (Ale ERP):** `<ALE_ERP>/docs/epics/<epic>/`
- `<epic>`: carpeta en kebab-case con el módulo y la épica, igual que las existentes (`billing-fee-guides`, `billing-sales-reports`). Si la épica ya tiene carpeta, úsala; si no, créala con su `epic.md`.
- Archivo: `US-<número HU>-<titulo-kebab-case>.md` (ej. `US-78199-nuevo-fee-guides.md`).
- Antes de escribir, lee un `US-*.md` y un `epic.md` existentes de la carpeta y copia su formato exacto.
- Si el archivo de esa HU ya existe, no lo sobrescribas: actualízalo y avisa qué cambió.

**Dónde (Ale HIS):** en `docs/epics/<epic>/` del repo que se va a modificar, dentro de `<ALE_HIS>` (por ejemplo `<ALE_HIS>/Frontend/his-mf-financial/app/docs/epics/`). Si no está claro cuál repo es, pregúntalo; no inventes la ruta.

**Formato del `US-*.md`** (el mismo de los documentos existentes):
```
# User Story: <número> - <código y título de la HU>

- **Epic**: <nombre> (#<número épica en Redmine>)
- **Sprint**: <sprint y fechas>
- **Frontend**: el desarrollador
- **Diseño**: <link del mockup, si viene>

## Historia
Como… quiero… para…

## Notas
- Ambigüedades, supuestos y lo que está pendiente de confirmar con el PO.

## Listas y bloqueos
| Lista | Campo / pantalla | Valores que pide la HU | Carga (`typeForId` / `listElementId`) | ID | Estado | Bloquea |
|---|---|---|---|---|---|---|

## Criterios de aceptación
Estado: `Pendiente` · `Cumple` · `Parcial` · `No cumple` · `Bloqueado` · `N/A (backend)`. ...

| ID | Sección | Criterio | Tipo | Resp. | Verif. | Pend. | Estado | Evidencia |
|---|---|---|---|---|---|---|---|---|
| <HU>-01 | ... | ... | UI / Validación / Comportamiento / Negativo / Datos / Estándar | FE / BE / FE+BE | Test / Código / Manual | Sí / No | Pendiente | |

## Historial de verificación QA
<!-- ... -->
```
- Un criterio por fila, atómico y verificable. ID `<HU>-NN`.
- Agrega siempre los criterios de **Estándar** del repo (i18n en/es, specs y lint, sin doble disparo al guardar, sin `[disabled]` sobre `formControlName`, sin `*` en obligatorios, componentes compartidos).
- `Pend. = Sí` en los criterios que dependen de una duda del PO.
- Estado inicial: `Pendiente`; Evidencia vacía.

**Actualiza el `epic.md`**: agrega la fila de la HU en la tabla *Implementation Status* (US | Feature | Criterios (cantidad) | Status = Pendiente | Documento con link relativo).

En el plan del Excel, pon en Notas la ruta relativa del documento (ej. `docs/epics/billing-fee-guides/US-78199-...md`) junto a la clave `<HU>-n`.

No hagas commit; los archivos quedan para que el desarrollador los revise.

### 4. Escribir en el Excel (con @sinergia-registro, en la misma respuesta)
- En la hoja **Plan**, una fila por tarea: #, Sprint, Proyecto, Inicio, Fin, HU, N° tarea (vacío), Título (el nombre propuesto), Alcance, Estimado (días), Estado = **"Sin número"**, Notas (la clave `<HU>-n`).
- Inicio y Fin: reparte las tareas en orden dentro de los días hábiles del sprint, después de las tareas que ya están planificadas. Usa los festivos de la hoja Listas.
- No toques la columna "Real (horas)": es fórmula.
- Sigue las reglas de escritura de `registro`: archivo cerrado, primera fila vacía de la tabla, recalcular y verificar.
- Si el Excel está abierto y no se puede guardar, dilo, deja la tabla lista en la respuesta para que el desarrollador la pegue en Excel (o con el complemento de Claude si lo usa), y ofrece escribirla cuando lo cierre.

### 4b. Dejar las tareas listas para Redmine
Crea `<REDMINE>/pendientes/tareas-<yyyyMMdd-HHmm>.json` con una fila por tarea propuesta, con el formato de `IDS-REDMINE.md`: `clave`, `parent_issue_id` (la HU), `subject`, `description` (alcance + ruta del documento `US-*.md`), `start_date`, `due_date`, `estimated_hours` (días × horas por día), `sprint_id` (ID del sprint en Redmine, no el número).
Dale al desarrollador los dos comandos: primero simula y después envía con `--ejecutar`:
```bash
cd "<REDMINE>"
./redmine.sh crear-tareas pendientes/tareas-<...>.json
./redmine.sh crear-tareas pendientes/tareas-<...>.json --ejecutar
```
Recuérdale revisar en Redmine que la tarea quedó en el sprint (el campo de sprint del plugin Agile todavía no está confirmado por API).

### 5. Mostrar el plan
Tabla: Clave | HU | Tarea propuesta | Estimado | Inicio | Fin | Estado | Documento.
Debajo: total estimado vs. días hábiles del sprint y holgura. Si se pasa de la capacidad, dilo claro.
Luego, las **listas y bloqueos** de cada HU con su estado y, si hay listas `Por verificar`, el bloque `sql` para correr.
Termina pidiendo: "Cuando crees las tareas en la plataforma, pásame los números (ej.: 80123-1 → 81501)".

### 6. Asignar los números
Cuando el desarrollador diga que ejecutó `crear-tareas`, lee el último `<REDMINE>/resultados/tareas-*.json` (clave → id). Si el desarrollador creó las tareas a mano y te da los números, úsalos.
- Busca cada fila en Plan por la clave de Notas (o por el título) y llena **N° tarea**.
- Cambia el estado de "Sin número" a **"Pendiente"**.
- No crees filas nuevas. Si una clave no aparece, avisa.
- Si quedan tareas sin número, lístalas.
- Ofrece pasar las tareas a `@equipo`.