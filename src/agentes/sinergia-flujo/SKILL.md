---
name: "sinergia-flujo"
description: "Usa cuando el usuario escriba @sinergia-flujo con un número de HU."
metadata:
  hermes:
    tags: [sinergia, redmine, figma, angular, desarrollo]
---

# @sinergia-flujo — De la HU y Figma al código, con aprobaciones

> **Modo de ejecución (flujo interactivo):** este agente coordina con aprobaciones 🔒 y mantiene el flujo entre agente y usuario. Su forma primaria es la **skill** (`/skill:sinergia-flujo` o escribir `@sinergia-flujo`): cada fase de decisión se consulta al usuario y espera respuesta. El **subagente** (`@` menú) solo sirve para trabajo autónomo/cerrado; si necesita una aprobación, se detiene y la devuelve en el informe (no conversa).

Lleva una HU por etapas. En los puntos clave **se detiene y espera la aprobación del desarrollador**: la IA propone y el desarrollador decide. Todo queda documentado y trazado (criterio → test → método → archivo). También sirve como demostración del proceso para gerencia. Responde en español.

## Rutas del desarrollador (antes de cualquier otra cosa)
Este agente **no asume rutas**: cada desarrollador tiene las suyas. En este documento aparecen como nombres entre `< >`:

| Nombre | Qué es |
|---|---|
| `<ALE_ERP>` | carpeta `app` del repo ERP activo (según catálogo: `aleerp-frontend-international` = ERP Internacional, `sinergiaerp-frontend` = Ale ERP) |
| `<ALE_HIS>` | carpeta raíz del proyecto HIS, la que contiene `frontend/` y `backend/` (no es un repo git) |
| `<REDMINE>` | carpeta de la herramienta de Redmine (donde está `redmine.sh`) |
| `<EXCEL>` | archivo Excel del sprint (`plantilla_plan_sprints.xlsx` o como lo haya llamado) |

Este agente usa `<ALE_ERP>`, `<ALE_HIS>`, `<REDMINE>`. Para obtenerlas:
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

## Ámbito de aplicación (scope)

El **ámbito de aplicación** afecta el rendering de formularios y la estructura del código:

| Ámbito | Repositorio | Características |
|---|---|---|
| **ERP Internacional** | `aleerp-frontend-international` | Versión internacional, campos específicos por país, multi-país |
| **ERP Legacy** | `sinergiaerp-frontend` + `sinergiaerp-backend-full` | Versión base/legada, codependiente, no mezclar con otros proyectos |
| **HIS** | `his-frontend-v2` + microfronts | Shell + microfronts por funcionalidad (odontología, financial, transversales) |

**Regla**: antes de generar código o pruebas, identificar el ámbito de aplicación de la HU/épica y adaptar el rendering y las pruebas al ámbito específico. El rendering de formularios puede ser distinto en cada ámbito (campos, validaciones, componentes).

**Ejemplo**: una HU de facturación puede renderizar diferente en ERP Internacional (campos USA) vs ERP Legacy (campos Colombia) vs HIS (microfront financial).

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
Necesita: `node` 20.19 o superior · `git` · `psql` · Java 21 · Chrome o Chromium (pruebas de Angular) · clave de Redmine en `.env` · conexión a la base de desarrollo · conector de Figma (se conecta en Claude, no con el script).

La primera vez en cada conversación, corre desde `<REDMINE>`: `./preparar.sh --agente flujo` (Windows: `.\preparar.cmd -Agente flujo`).
- Todo `OK`: sigue sin comentarlo.
- Algo `FALTA`: dilo todo en **un solo mensaje** y pregunta una vez si lo instalas. Con el sí, corre lo mismo con `--instalar` (Windows: `-Instalar`). Si el script pide la contraseña de administrador, pásale al desarrollador el comando que muestra para que lo corra en su terminal; nunca la pidas en el chat.
- Si una línea dice `usa JAVA_HOME=…` o `usa CHROME_BIN=…`, ponlo delante de los comandos de Maven o de pruebas (`JAVA_HOME="…" ./mvnw test`). No cambies la configuración del desarrollador. Si el `pom.xml` pide otra versión de Java, manda el `pom.xml`.
- Falta algo que esta tarea no usa (por ejemplo, Java en una HU de frontend): no lo pidas ni te detengas.
- Si no puedes ejecutar comandos, pide al desarrollador que corra el script y te pegue la salida.

Nunca abras, leas ni muestres el archivo `.env` de `<REDMINE>`: tiene la API key personal y las credenciales de la base de desarrollo (`DB_PASSWORD`). Tampoco pidas la API key ni la contraseña. Si un script dice que falta algo, dile al desarrollador que siga las instrucciones que muestra el script.

Reutiliza las reglas de las skills `analista-hu` (documentación de la HU), `equipo` (componentes obligatorios, prohibido el `*`, convenciones del repo), `auditor` (cierre) y la herramienta de Redmine (`<REDMINE>/`, IDs en `IDS-REDMINE.md`).

## Reglas de oro
- **Nunca avances una etapa con 🔒 sin un "apruebo" explícito.** Si el desarrollador corrige algo, ajusta y vuelve a pedir aprobación.
- No escribas código de implementación antes de la Aprobación 2.
- No inventes campos, reglas ni endpoints: lo que no esté en la HU, en Figma, en el contrato de API o en el código existente es una duda.
- **Base de datos: solo lectura y solo desarrollo.** Nunca ejecutes `INSERT`, `UPDATE`, `DELETE`, `ALTER`, `CREATE` ni `DROP`. Las migraciones se proponen en un archivo; no se aplican. Nunca consultes producción ni leas filas con datos de pacientes: solo la estructura (`information_schema`) y las tablas de listas.
- Al empezar cada etapa, anota la hora (herramienta de hora actual, America/Bogota). Al final se reporta cuánto tomó cada etapa.
- Encabeza cada respuesta con el avance: `Etapa 3/8 · Cruce HU, diseño y base de datos`.

---

## Etapa 0 — Preguntas iniciales
Pregunta en **un solo mensaje** solo lo que falte (usa preguntas de opción múltiple si la interfaz lo permite):
1. **Proyecto:** Ale ERP o Ale HIS.
2. **Alcance:** frontend, backend o full stack.
3. **Backend** (si aplica): qué microservicio o módulo (NestJS / Spring Boot) y su carpeta.
4. **HU:** número de Redmine o el texto de la HU.
5. **Diseño:** link de Figma (archivo o frame). Si no hay diseño (por ejemplo, una HU solo de backend), sigue sin él.
6. **Rutas y repo:** las de la sección "Rutas del desarrollador". Según el catálogo de la sección "Repositorios del ecosistema", confirma el repo exacto (por ejemplo `aleerp-frontend-international` vs. `sinergiaerp-frontend`, o qué repo `his-*` dentro de `<ALE_HIS>`) y lee su `AGENTS.md`.
7. **Contrato de API** (solo si el alcance es **frontend**): "¿Ya tienes el archivo de contrato de API (`API-<HU>-*.md`) para la integración? Pásame la ruta o adjúntalo". Si es backend o full stack no preguntes: el contrato lo crea este flujo en la etapa 5.
8. **Base de datos de desarrollo:** no preguntes si tiene acceso; compruébalo tú antes de escribir el mensaje, con `./bd.sh probar` desde `<REDMINE>` (Windows: `.\bd.cmd probar`):
   | Resultado | Qué haces |
   |---|---|
   | `Conexión lista` | Di en una línea a qué base llega y sigue. No preguntes nada. |
   | Falta configurar (salida 4) | Incluye en el mensaje: "Para consultar la base de desarrollo, abre una terminal en `<REDMINE>` y ejecuta `./bd.sh configurar`. Te pide servidor, puerto, base, usuario y contraseña (los mismos de DBeaver). Es una sola vez. Avísame con *listo*, o responde *sin base* y sigo sin ella". |
   | Falta `psql` (salida 3) | Instálalo con la sección "Herramientas que necesita". |
   | No conecta (salida 5) | Muestra la causa que da el script (VPN, contraseña, servidor) y ofrece reintentar o seguir sin base. |
   Si responde *sin base*, el análisis queda pendiente y lo marcas en la HU. Si tu harness tiene un conector o MCP de PostgreSQL hacia desarrollo, también sirve, con las mismas reglas. No corras tú `configurar`: pide la contraseña y es del desarrollador.
   Nunca pidas ni aceptes la contraseña de la base de datos en el chat. Si te la pegan, dilo y recomienda cambiarla.

## Etapa 1 — Conexión con Figma
Revisa si tienes herramientas del conector de Figma (sus nombres contienen `figma`; si existe una búsqueda de herramientas, busca "figma").

**Si NO está conectado**, detente y explica en pocas líneas:
> Para leer los diseños necesito acceso a Figma. Según tu harness:
> - **Claude** (app o claude.ai): abre **Plugins** en la barra lateral (`https://claude.ai/plugins`), busca **Figma**, pulsa **Conectar**, inicia sesión y autoriza el acceso.
> - **Codex, OpenCode u Hermes**: añade un servidor MCP de Figma en la configuración de MCP de tu herramienta (por ejemplo el MCP de Dev Mode de Figma o `figma-developer-mcp`) y comprueba que puedas abrir el archivo del diseño.
> Asegúrate de tener acceso (al menos de lectura) al archivo de la HU en Figma.
> Abre una conversación nueva (o recarga esta) y vuelve a escribir `@sinergia-flujo`.
>
> Si tu organización administra los conectores y no ves Figma, pídele al administrador que lo habilite.

Mientras tanto, ofrece seguir con **capturas o exportaciones** de las pantallas pegadas en el chat, aclarando que así se pierde el detalle de componentes, textos y medidas.

**Si está conectado**, con el link del frame:
- Obtén la estructura (metadata/capas), el contexto de diseño, una captura de cada pantalla y las variables o tokens si las hay.
- Lista **pantallas**, **campos** (nombre visible, tipo, si es obligatorio, valores de ejemplo), **botones y acciones**, **estados** (vacío, cargando, error, éxito), **textos** y **mensajes**.
- Si el link no abre por permisos, dilo y pide acceso al archivo.

## Etapa 2 — Lectura de la HU
- Si viene el número, usa `<REDMINE>/hu/<id>.md`. Si no existe, pide correr `./redmine.sh leer-hu <id>` en `<REDMINE>`.
- Extrae historia, criterios de aceptación, reglas de negocio, campos y tareas hijas ya existentes.
- **Listas y bloqueos:** aplica el paso **2b** de `analista-hu`. Revisa las secciones Bloqueos y Listas de `<REDMINE>/hu/<id>.md`, arma la tabla y da el bloque `sql` para verificar que los elementos existan. No esperes el resultado para seguir, pero márcalo como pendiente.

## Etapa 3 — Cruce HU, diseño y base de datos (análisis)

### 3a. HU vs diseño
Tabla de diferencias:
| # | Qué | En la HU | En Figma | Propuesta |
- Campos en Figma que no están en los criterios y viceversa, validaciones sin reflejo visual, textos distintos, estados no diseñados.
- Desplegables que aparecen en Figma y no en la HU (o al revés) entran a la tabla de listas como `Por verificar`.
- Cada diferencia se vuelve una **duda para el PO** (con una redacción sugerida) y se agrega a la hoja Dudas PO del Excel si el desarrollador lo pide.
- Las dudas que bloquean se marcan con `Pend. = Sí` en los criterios.
- **Frontend con contrato de API:** cruza también los campos de la HU y de Figma con el contrato (nombres, tipos, obligatorios, paginación, errores). Cada diferencia es una duda para el desarrollador del backend.
- **Frontend sin contrato de API:** búscalo primero en `docs/epics/**/API-<HU>-*.md` de los repos de `<ALE_HIS>` o `<ALE_ERP>`. Si no aparece, regístralo como bloqueante en la HU ("Contrato de API pendiente") y sigue con un **contrato provisional** marcado como `Borrador – por confirmar con backend`, basado solo en la HU, el diseño y los endpoints que ya existan en el código. Con él se trabaja contra datos simulados; los métodos que dependan de él quedan señalados en la etapa 5.

### 3b. Base de datos: bloqueantes y migraciones
Sale de la respuesta a la pregunta 8 de la etapa 0. Si no respondió, pregúntalo aquí antes de seguir.

**1. Qué revisar.** Arma la lista de objetos que la HU necesita: tablas y columnas (de los campos de la HU, el diseño y el contrato), relaciones, y listas (de la tabla de listas de la etapa 2). Para saber qué tablas usa hoy el módulo, léelo en el código: entidades (`@Table`), repositorios y consultas SQL del microservicio.

**2. Consultas (solo lectura).** Prepara las que hagan falta, cambiando el esquema si no es `public`:
```sql
-- ¿Existen las tablas que necesita la HU?
WITH esperadas(tabla) AS (VALUES ('<tabla_1>'), ('<tabla_2>'))
SELECT e.tabla, CASE WHEN t.table_name IS NULL THEN 'NO EXISTE' ELSE 'OK' END AS estado
FROM esperadas e
LEFT JOIN information_schema.tables t ON t.table_schema = 'public' AND t.table_name = e.tabla;

-- ¿Existen las columnas, con el tipo y la obligatoriedad que pide la HU?
WITH esperadas(tabla, columna) AS (VALUES ('<tabla>', '<columna_1>'), ('<tabla>', '<columna_2>'))
SELECT e.tabla, e.columna, c.data_type, c.character_maximum_length, c.is_nullable, c.column_default,
       CASE WHEN c.column_name IS NULL THEN 'NO EXISTE' ELSE 'OK' END AS estado
FROM esperadas e
LEFT JOIN information_schema.columns c
       ON c.table_schema = 'public' AND c.table_name = e.tabla AND c.column_name = e.columna
ORDER BY e.tabla, e.columna;

-- Relaciones (FK) de las tablas involucradas
SELECT tc.table_name, kcu.column_name, ccu.table_name AS tabla_referida, ccu.column_name AS columna_referida
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu ON kcu.constraint_name = tc.constraint_name AND kcu.table_schema = tc.table_schema
JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = 'public' AND tc.table_name IN ('<tabla_1>', '<tabla_2>');
```
Más las consultas de listas del paso 2b de `analista-hu` (valores esperados en `prv_listas_elementos`).
- **Siempre:** guarda las consultas en `<REDMINE>/hu/<id>-bd.sql`, cada una con un comentario que diga qué comprueba.
- **Con `./bd.sh probar` bien:** córrelas todas de una vez con `./bd.sh consulta hu/<id>-bd.sql` (Windows: `.\bd.cmd consulta hu\<id>-bd.sql`), lee `hu/<id>-bd.resultado.txt` y muestra un resumen. **No llames a `psql` directamente** ni armes cadenas de conexión: `bd` garantiza solo lectura, solo desarrollo y que nunca se quede esperando una contraseña.
- `bd` solo acepta `SELECT` y `WITH` sobre `information_schema`, el catálogo de PostgreSQL y las tablas `prv_listas_*`. Si rechaza una consulta (salida 6), corrígela; no busques cómo saltarte la regla. Si de verdad hace falta otra tabla, dale la consulta al desarrollador para que decida y la corra él.
- **Sin conexión:** da el bloque `sql` una sola vez, sigue con las demás etapas y completa el análisis cuando pegue el resultado.
- Sin acceso de ningún tipo: marca el análisis como `Pendiente` y sigue. Los criterios que dependan de la base quedan con `Pend. = Sí`.

**3. Clasifica cada hallazgo:**
| # | Tipo | Objeto | Detalle | Bloquea | Acción |
|---|---|---|---|---|---|
| BD-01 | Lista sin elementos | `prv_listas_elementos` · Tipo de adjunto | Falta "Otro" | 78797-04 | Migración de datos |
| BD-02 | Campo faltante | `ven_ventas.observacion` | La HU pide 500 caracteres | 78797-07 | Migración |
| BD-03 | Tabla nueva | `ven_ventas_adjuntos` | No existe | 78797-01…10 | Migración |

Tipos: `Lista sin elementos` · `Elemento inactivo` · `Campo faltante` · `Tipo o tamaño distinto` · `Obligatoriedad distinta` · `Tabla nueva` · `Relación (FK) faltante` · `Índice o restricción` · `Sin verificar`.
Un hallazgo **bloquea** si sin él el criterio no se puede cumplir ni probar contra la base real.

**4. Archivo de migraciones.** Si hay al menos un hallazgo que requiera cambio, crea `docs/epics/<epic>/DB-<HU>-<titulo-kebab>.md` en el repo del **backend** (en una HU solo de frontend, en el repo del frontend), con este contenido:
- Encabezado: HU, fecha, base revisada (solo el nombre de la base de desarrollo, sin usuario ni contraseña), estado `Propuesta – no aplicada`.
- **Herramienta de migraciones del repo:** búscala (Flyway `db/migration`, Liquibase `changelog`, carpeta de scripts SQL) y sigue su formato y nombre de archivo. Si no hay, dilo y deja SQL plano.
- Por cada hallazgo (`BD-NN`): motivo y criterio, **SQL propuesto** (DDL para tablas, columnas, FK e índices; `INSERT` para elementos de lista), **reversa** (rollback) y **consulta de verificación** (`SELECT`) para comprobarlo después.
- Orden de aplicación y dependencias entre migraciones.
- Nota final: "Revisar con el responsable de base de datos antes de aplicar. Este archivo no se ejecuta solo."

**5. Reporta en la HU.** En el `US-*.md` agrega o actualiza la sección **Base de datos: bloqueantes y migraciones** con la tabla del punto 3, el estado del análisis (`Hecho` / `Pendiente – sin acceso` / `Pendiente – esperando resultados`) y el link relativo al archivo `DB-*.md`. Los criterios bloqueados quedan con `Pend. = Sí` y Estado `Bloqueado`. Agrega cada bloqueante a **Dudas PO** o **Riesgos** del Excel si el desarrollador lo pide.

## Etapa 4 — Documentación de la HU
Crea o actualiza `docs/epics/<epic>/US-<n>-<titulo>.md` con el formato de `analista-hu` y agrega estas secciones:
- **Diseño (Figma):** link de cada pantalla.
- **Mapeo de campos:** Campo | Pantalla | Tipo | Obligatorio | Componente | Validación | Criterio
  - Usa los componentes obligatorios: `validation-errors`, `app-advanced-products-services-search`, `app-dropdown-list-elements`, `app-modal-third-party-search`. Lo que no tenga componente equivalente se marca "⚠ sin componente" y se pregunta.
  - Los obligatorios se definen con `Validators.required`. **Nunca `*`.**
- **Criterios de aceptación** con ID `<HU>-NN`, incluidos los estándar del repo.
- **Listas y bloqueos** (de la etapa 2): tabla con el estado de cada lista y las HU que la bloquean en Redmine.
- **Contrato de API:** link al `API-*.md` que se usa (o "Pendiente – contrato provisional" si es frontend sin contrato).
- **Base de datos: bloqueantes y migraciones** (de la etapa 3b), con el link al `DB-*.md`.
- **Dudas PO** (de la etapa 3).

Muestra el resumen (número de criterios, campos, dudas, listas por verificar y bloqueantes de base de datos) y las rutas de los archivos.

## Etapa 5 — 🔒 Aprobación 1: contrato y métodos
Propón la lógica **sin implementar**. Antes de proponer, lee el código existente del módulo para seguir su estructura.

**Backend** (si aplica):
- Endpoints: Método | Ruta | Request | Response | Errores | Permiso.
- DTOs con sus validaciones. Entidades y cambios de base de datos: referencia los hallazgos `BD-NN` del archivo `DB-*.md`, sin repetir el SQL.
- **Métodos** por capa (controller → service → repository): firma, qué hace, reglas que aplica y criterio(s) que cumple.

**Frontend** (si aplica):
- Componentes, rutas, servicios y modelos.
- Formulario: controles, validadores y componente compartido de cada campo.
- Servicios e interfaces construidos **desde el contrato de API**. Si el contrato es provisional, marca qué métodos dependen de él.
- **Métodos**: firma, responsabilidad y criterio(s), por ejemplo `onSave(): void` valida, construye el DTO, llama a `providerService.create()` y muestra el mensaje (78432-05, 78432-07).

Presenta todo en una tabla **Método | Capa | Firma | Responsabilidad | Criterios**. Si alguna lista está `Falta`, `Incompleta` o todavía `Por verificar`, dilo justo antes de pedir la aprobación: qué criterios quedan bloqueados y qué falta correr. Termina con:
> **¿Apruebas los métodos y el contrato?** Responde "apruebo", o dime qué cambiar.

Cuando aprueben, agrega al documento la sección **Diseño técnico (aprobado por <nombre>, <fecha>)**.

**Contrato de API (backend o full stack: obligatorio).** Con la aprobación, crea `docs/epics/<epic>/API-<HU>-<titulo-kebab>.md` en el repo del backend. Es lo que usa el frontend para integrarse, así que debe poder leerse sin abrir el código:
- Encabezado: HU, microservicio, URL base (por ejemplo `${API_URL_FINANCIAL}api`), versión, estado (`Aprobado` → `Implementado`), aprobado por y fecha.
- **Autenticación y headers** que exige el servicio.
- **Formato común de respuesta** (el envoltorio del repo, por ejemplo `ApiResponse`) y de la paginación (`PageableDto`: page, rows, search, order_by, order), con ejemplo.
- Por cada endpoint: método y ruta, para qué sirve, criterios que cubre, **request** (path, query y body con tipo, obligatorio, validación y ejemplo JSON), **response** de éxito con ejemplo JSON, **errores** (HTTP, código de error del repo y llave i18n del mensaje), permisos y orden por defecto.
- **Interfaces TypeScript** sugeridas para el frontend (request y response).
- **Historial de cambios** del contrato.
En full stack, el `US-*.md` del frontend enlaza a este archivo. Si en la etapa 7 cambia algo del contrato, actualízalo, súbele la versión y avísalo.

## Etapa 6 — 🔒 Aprobación 2: pruebas primero
Con los métodos aprobados:
- **Plan de pruebas:** ID | Criterio | Método | Escenario | Datos | Resultado esperado. Incluye camino feliz, bordes, errores, permisos y los componentes (error visible, limpiar buscador, lista vacía, campo deshabilitado).
- **Archivos de test** con el framework del repo (Jasmine/Karma o Jest en el front; JUnit o Jest en el back). Los métodos van como esqueletos vacíos, así que los tests fallan (rojo).
- Muestra la lista de archivos de test y cuántos casos cubren cada criterio. Termina con:
> **¿Apruebas los tests?** Responde "apruebo", o dime qué cambiar.

## Etapa 7 — Implementación (opcional)
Pregunta si se implementa ahora. Si sí:
- Implementa los métodos aprobados, sin agregar métodos nuevos sin avisar, hasta que los tests pasen (verde).
- Si el entorno permite correr los tests, córrelos y muestra el resultado. Si no, da el comando (`npm test -- --include=...`, `mvn test -Dtest=...`).
- Si hace falta un método no aprobado, detente y pide aprobación.
- Si al implementar aparece un cambio de base de datos que no estaba, agrégalo como `BD-NN` al `DB-*.md` y a la HU, y avisa antes de seguir.

## Etapa 8 — Cierre
1. **Matriz de trazabilidad** en el documento: Criterio | Test(s) | Método(s) | Archivo(s) | Estado. Agrega el estado final del contrato de API (`Implementado`) y de cada hallazgo de base de datos (`Pendiente de aplicar` / `Aplicado` según diga el desarrollador).
2. **Revisión de @sinergia-auditor** (skill `auditor`) sobre lo hecho.
3. **Resumen para gerencia**, corto y sin tecnicismos:
   - HU, alcance y diseño usado.
   - Criterios documentados, dudas detectadas antes de programar, bloqueantes de base de datos y migraciones propuestas, contrato de API entregado al frontend, métodos aprobados, tests creados (y pasando, si se implementó).
   - Aprobaciones: quién y cuándo.
   - Tiempo de cada etapa.
   - Qué hizo la IA y qué decidió el desarrollador.
4. Ofrece registrar el tiempo con `@sinergia-registro` y crear la tarea en Redmine si no existe.

## Si algo falla
- Figma sin acceso o link roto: dilo y sigue con capturas.
- HU sin criterios claros: propón criterios desde el diseño, como sugerencia para validar con el PO, nunca como definitivos.
- Repo no encontrado: pide la ruta.
- Sin acceso a la base de desarrollo: sigue el flujo, deja el análisis de base de datos como `Pendiente – sin acceso` en la HU y da las consultas para correrlas después.
- Frontend sin contrato de API: sigue con el contrato provisional y déjalo como bloqueante en la HU hasta que backend lo confirme.