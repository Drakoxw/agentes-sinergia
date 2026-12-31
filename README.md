# Software Factory SDK — Tecnologías Sinergia

SDK de IA para la empresa: **7 agentes portables** + herramienta **Redmine** + generador de variantes. Trabaja las HU de **ERP Internacional / Ale ERP** y **Ale HIS** desde la lectura en Redmine y el diseño en Figma hasta el código probado, con registro de tiempos.

> La IA propone y tú decides. Ningún agente sube código; los tiempos solo se envían a Redmine cuando tú confirmas.

![Ciclo de desarrollo][Image 1]

[Image 1]: ciclo_de_desarrollo.jpeg

## Casos de uso: cuándo usar @sinergia-manager vs @sinergia-flujo vs @sinergia-flujo-analista vs @sinergia-qa-integral

### Usa `@sinergia-qa-integral` (QA Integral) cuando:
- Necesitas el **visto bueno para el deploy a producción** (o el bloqueo): es la **última muralla infranqueable** y ninguna HU ni épica sale a producción sin pasar por aquí.
- Necesitas validar **calidad integral** de cada HU, épica o ruta crítica: **100% de cobertura por HU** (cada input/campo, cada línea de la HU, cada criterio del SDD).
- Cada input/campo/validación/botón/mensaje debe tener **al menos una feature E2E** (`features/NN-<feature>.spec.ts`).
- Debes ejecutar pruebas E2E **agrupando la épica y luego las HU** (`npm run test:e2e:epic-<id>`, `npm run test:e2e:us-<id>`).
- Necesitas **evidencia por HU** en el formato establecido (plantilla `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx`: casos `CP-NNN` con `PASO/FALLO` + capturas). Herramienta: `src/qa/llenar_evidencia.py`.
- Quieres un **reporte Excel por HU**, guardado donde elijas (por defecto, tu escritorio) y ordenado por épica, una **alerta de los fallos** encontrados y, **solo si lo autorizas**, crear los bugs en la HU de Redmine (`crear-bugs`).
- El ámbito de aplicación (scope) afecta el rendering de formularios (ERP Internacional vs Legacy vs HIS): el renderizado se verifica por ámbito.
- Si un requerimiento no tiene feature, un CP está en `FALLO` o falta evidencia → **BLOQUEO**: lista exactamente qué falta y quién lo resuelve.

### Usa `@sinergia-flujo-analista` (Flujo Analista) cuando:
- Tienes un **requerimiento completo** (prototipo, no mockup) y necesitas coordinar el equipo de análisis y calidad.
- Necesitas un **proceso estructurado en 3 fases**: Análisis (@sinergia-preanalisis, @sinergia-rfp, @sinergia-diseno, @sinergia-diagrama, @sinergia-dbml), Calidad (@sinergia-qa-plan, @sinergia-qa-auto), y Desarrollo (@sinergia-flujo, @sinergia-auditor).
- El agente orquesta el trabajo del equipo de análisis y QA **en paralelo** a @sinergia-manager y @sinergia-flujo.
- Necesitas que el **Líder de análisis y PO** presenten el requerimiento y aprueben cada fase.
- El agente coordina la **retroalimentación** y **aprobación** en cada fase antes de pasar a la siguiente.
- El flujo incluye **decisiones de aprobación** (rombos) en puntos clave: "Líder de análisis aprueba", "PO aprueba", "Líder QA aprueba".

### Usa `@sinergia-manager` (Gerente de Épica) cuando:
- Tienes una **épica** con múltiples HU relacionadas y necesitas coordinar todo el alcance.
- Necesitas **distribuir tareas** entre desarrolladores (ej. "1 back, 1 front, 1 fullstack") y el agente te propone una tabla equitativa evitando bloqueos.
- Quieres definir el **orden de implementación** de las HU (por dependencias, módulo, roadmap).
- El agente debe **consultarte** sobre nombres de métodos, en qué repos quedarán las HU (front/back), y el diseño de endpoints antes de generar contratos.
- El agente puede **crear tareas en Redmine** con tu aprobación (`sí`) o mostrarte una tabla de distribución sin crear (`no` / `solo mostrar`).
- El agente valida que no mezcles el ERP legacy (`sinergiaerp-frontend` + `sinergiaerp-backend-full`) con otros proyectos.
- El agente pregunta permanente: cuántos developers hay, cuál es el orden, el diseño de endpoints.

### Usa `@sinergia-flujo` (Flujo HU) cuando:
- Tienes una **HU individual** y la quieres llevar desde Figma hasta código probado en 8 etapas estructuradas.
- Necesitas un **proceso paso a paso** con aprobaciones explícetas en las etapas 5, 6 y 7 (contratos, pruebas, implementación).
- El agente te guía a través de las **8 etapas**: Etapa 0 (preguntas iniciales) hasta Etapa 8 (cierre y matriz de trazabilidad).
- El agente cruza la HU con diseños Figma (Etapa 1) y valida queries SQL de solo lectura (Etapa 3).
- El agente verifica listas de elementos, campos nuevos y bloqueantes en cada HU.
- El agente pregunta en etapas específicas: "¿Tienes base de datos?", "¿Listas definidas?", "¿Contrato de API listo?", "¿Hay casos de prueba?", "¿Se implementa ahora?".

---

## Qué trae

- **7 agentes** (skills) portables a 4 arneses: Claude Code, Codex, OpenCode y Hermes.
- **CLI de Redmine**: leer HU, crear tareas, registrar tiempos (simulación + `--ejecutar`).
- **SQL de solo lectura** (`redmine/bd.mjs`): consulta la base de desarrollo; nunca muta, nunca producción, nunca datos de pacientes.
- **Generador** (`build.py`): valida esquemas contra `contratos/` y construye `dist/` + zips por plataforma.
- **Evals golden** (8 casos) + telemetría local.

## Estructura

```
.
├─ src/agentes/         fuente única: 7 agentes (SKILL.md + manifest.yaml)
├─ build.py             valida esquemas y construye dist/ + zips
├─ contratos/           esquema-manifest.json · repositorios.json · esquema-repositorios.json · mapa-ecosistema.json · codigos.json · herramientas.json
├─ evals/               eval.py + casos/ (8 golden)
├─ redmine/             bd.mjs (SQL solo lectura) · preparar.sh/.ps1 · CLI · panel
├─ dist/                salida de build (ignorada por git)
├─ LEEME.md             qué hace cada agente (detallado)
├─ INSTALACION.md       instalación paso a paso (Windows/Linux/macOS)
├─ package.json         scripts npm + versión semver
└─ plantilla_plan_sprints.xlsx    Excel del sprint
```

## Mapa del ecosistema (21 proyectos)

Fuentes de verdad en `contratos/`:
- **`repositorios.json`** (+ `esquema-repositorios.json`): los **21 proyectos** de Tecnologías Sinergia (20 de `CONTEXTO-HIS.md` más el backend legacy `sinergiaerp-backend-full`) con nombre, URL de CodeCommit (o `null` si falta confirmarla), tipo, stack, alcance en código, ruta, puerto/prefijo, relación y el `AGENTS.md` donde viven las reglas de cada repo.
- **`mapa-ecosistema.json`** (derivado de `CONTEXTO-HIS.md`): arquitectura, capas, puertos y prefijos, colas RabbitMQ, rutas clave del código, **a dónde apuntar según la funcionalidad**, **política de selección de repositorios**, **flujo git antes de tocar código** e **información de la HU por rol**.

`build.py` valida ambos y genera en `dist/contexto/`: `REPOSITORIOS.md`, `repositorios.json`, `MAPA-ECOSISTEMA.md`, `mapa-ecosistema.json`, además del índice en `AGENTS.md` y `CLAUDE.md`.

| Ecosistema | Proyectos |
|---|---|
| **ERP Internacional / Ale ERP** | `aleerp-frontend-international` (versión internacional), `sinergiaerp-frontend` (base/legado), `aleerp-backend-international` (Laravel multi-país) |
| **ERP legacy (cerrado)** | `sinergiaerp-backend-full` (backend base/legado, codependiente de `sinergiaerp-frontend`) |
| **HIS — shell y microfronts** | `his-frontend-v2` (shell), `his-mf-transversales`, `his-mf-odontologia`, `his-mf-financial`, `his-mf-librerias` |
| **HIS — microservicios y API** | `his-ms-backend-admisiones`, `his-ms-backend-agenda`, `his-ms-backend-parameter`, `his-ms-backend-security`, `his-ms-backend-terceros`, `his-ms-odontologia`, `his-ms-transversales`, `his-ms-financial`, `his-ms-files`, `his-prints-api` |
| **HIS — soporte** | `his-ms-backend-liquibase` (migraciones y semilla), `his-ms-library` (librería Java en Nexus) |

**Regla clave:** una HU o épica puede necesitar o afectar **más de un proyecto/repositorio**. Antes de actuar, los agentes arman el mapa de impacto «de dónde y a dónde apuntar» (pantalla → prefijo/puerto → microservicio → base de datos / Liquibase → transversales → librerías / RabbitMQ → shell) y declaran los repos origen y destino. **ERP Internacional** es la versión internacional de **Ale ERP**, no el mismo repo. Para ampliar el mapa, edita `contratos/repositorios.json` o `contratos/mapa-ecosistema.json` y corre `npm run build`.

### Política de selección de repositorios

- **ERP legacy** (`sinergiaerp-frontend` + `sinergiaerp-backend-full`): son **codependientes**, se analizan y modifican juntos, y **no se deben usar otros proyectos** para una HU del ERP legacy. Si la HU pide algo de otro proyecto, confirma con el usuario si realmente corresponde al ERP internacional o a HIS.
- **ERP internacional**: `aleerp-frontend-international` usa por defecto `aleerp-backend-international` (y depende de `his-ms-backend-security`). Antes de implementar, **pregunta al usuario** si corresponde ese backend o un repo más especializado. Las nuevas impresiones/exportables se hacen en `his-prints-api` y se migrarán progresivamente las actuales desde `aleerp-backend-international`. Las nuevas HU con alcance HIS pueden usar los demás repositorios del ecosistema.

### Antes de tocar código: ramas y contratos API

Quienes modifiquen código (back, front, fullstack) deben, **antes de tocar una línea**:
1. Pararse en `develop` y actualizarla (`git checkout develop` + `git pull`).
2. Crear una rama nueva desde `develop` con **prefijo de la épica** (ej. `<id-epica>/<slug-o-HU>`); esa rama es el punto de partida de los demás desarrolladores.
3. Nunca commitear directo en `develop`.

Cuando back o full stack generen **contratos API**, pregunten si se crean solo en el/los repositorio(s) de **backend** o también en los respectivos **frontends** (creando para cada front su rama desde `develop`).

### Información de la HU según el rol (solo lo relevante)

| Rol | Necesita de la HU | NO necesita |
|---|---|---|
| **back** | contratos/endpoints API, entidades y migraciones de BD, reglas de negocio, autenticación/permisos, colas | diseño visual, nombres de archivos ni estructura interna del front |
| **front** | diseño Figma y componentes, contrato API, i18n, estados de UI, criterios de aceptación | migraciones de BD, SQL ni estructura interna del back |
| **fullstack** | todo: diseño, contratos API, reglas de negocio, migraciones, permisos | — |
| **qa / uiux / sec** | criterios de aceptación, contratos API, diseño, autenticación/permisos según corresponda | detalles internos de capas ajenas |

Para ampliar el mapa, edita `contratos/repositorios.json` o `contratos/mapa-ecosistema.json` y corre `npm run build`.

## Los agentes

| Agente | Trigger | Para qué |
|---|---|---|
| `manager` | `@sinergia-manager` | Mapea la épica, valida bloqueantes y listas contra la BD; coordina al equipo |
| `lider` | `@sinergia-lider` | Pone a trabajar al equipo en orden (análisis, UI/UX, dev, pruebas, seguridad, auditoría) |
| `equipo` | `@sinergia-dev` `@sinergia-qa` `@sinergia-uiux` `@sinergia-sec` | Roles sueltos que siguen las reglas del equipo |
| `analista-hu` | `@sinergia-hu` | Lee y documenta la HU, propone tareas y las agrega al plan del Excel |
| `flujo-hu` | `@sinergia-flujo` | Lleva la HU de Figma al código en 8 etapas con 2 aprobaciones; analiza BD y contrato de API |
| `auditor` | `@sinergia-auditor` | Revisa si lo hecho se desvía de la HU, el plan o las convenciones |
| `registro` | `@sinergia-registro` | Anota horas en la bitácora del Excel y prepara el envío a Redmine |
| `flujo-analista` | `@sinergia-flujo-analista` | Orquesta el equipo de análisis y QA en paralelo a @sinergia-manager y @sinergia-flujo |
| `preanalisis` | `@sinergia-preanalisis` | Elaborar documento de preanálisis a partir del requerimiento |
| `rfp` | `@sinergia-rfp` | Realizar RFP (Request for Proposal) |
| `diseno` | `@sinergia-diseno` | Realizar diseño visual/técnico |
| `diagrama` | `@sinergia-diagrama` | Realizar diagramas de flujo |
| `dbml` | `@sinergia-dbml` | Base de datos en DBML |
| `qa-plan` | `@sinergia-qa-plan` | Elaborar planes de pruebas |
| `qa-auto` | `@sinergia-qa-auto` | Generar scripts de automatización |
| `qa-integral` | `@sinergia-qa-integral` | Visto bueno o bloqueo del deploy a producción: cobertura E2E 100% por HU + evidencia en el formato de casos de prueba |

Jerarquía de coordinación: **@sinergia-manager** (épica) → **@sinergia-lider** (HU) → **equipo** (`@sinergia-dev`/`@sinergia-qa`/`@sinergia-uiux`/`@sinergia-sec`); los transversales `@sinergia-hu`, `@sinergia-flujo`, `@sinergia-auditor`, `@sinergia-registro`, `@sinergia-flujo-analista` y `@sinergia-qa-integral` apoyan según la tarea.

Reglas transversales: usar los componentes compartidos (`validation-errors`, `app-advanced-products-services-search`, `app-dropdown-list-elements`, `app-modal-third-party-search`), **nunca `*` para marcar campos obligatorios**, todos los textos con i18n, escribir las pruebas antes del código y no tocar código fuera de la HU sin aprobación.

## Inicio rápido

```bash
# 1. Configura credenciales (Redmine + BD) — el .env está en .gitignore
cp redmine/.env.example redmine/.env
# edita REDMINE_API_KEY y DB_HOST/DB_PORT/DB_DATABASE/DB_USERNAME/DB_PASSWORD

# 2. Bootstrap: instala herramientas faltantes, construye y corre los evals
./redmine/preparar.sh --evals            # Linux / macOS
.\redmine\preparar.ps1 -Evals            # Windows (PowerShell)

# 3. Build y evals (Node ≥ 20 + Python)
npm run build
npm run eval
```

## Cómo usar

Es una herramienta para que cualquier usuario trabaje las HU de Redmine y el Excel del sprint con ayuda de agentes de IA. El repo trae la fuente; los artefactos (`dist/`, zips) los genera `build.py`. Sigue estos pasos en orden:

**1. Herramientas.** Abre una terminal en la carpeta del repo y revisa qué falta:
- Linux / macOS: `./redmine/preparar.sh` (revisa) o `./redmine/preparar.sh --instalar` (instala lo que falte)
- Windows: `.\redmine\preparar.ps1` (PowerShell) o `preparar.cmd`

Necesita Node ≥ 20, git, psql y Python con openpyxl.

**2. Credenciales.** Copia la plantilla y pon tus valores:
```bash
cp redmine/.env.example redmine/.env
```
En `redmine/.env` reemplaza `REDMINE_API_KEY` (la sacas de redmine.aleerp.com → Mi cuenta → Clave de acceso API) y los datos de la base (`DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD`). El `.env` está en `.gitignore`: nunca lo compartas ni lo subas al repo.

**3. Construye.**
```bash
python build.py
```
Valida los esquemas y genera `dist/` (variantes por plataforma) y `agentes/` (zips). Atajo que además corre las pruebas: `./redmine/preparar.sh --evals`.

**4. Instala los agentes** en tu asistente:
- **Claude**: sube cada zip de `agentes/` en claude.ai/plugins → Agregar → Subir plugin.
- **Codex**: `cp dist/codex/skills/* .agents/skills/`
- **OpenCode**: `cp dist/opencode/skills/* .opencode/skills/`
- **Hermes**: `cp dist/hermes/skills/*` a la carpeta de skills de Hermes.

Copia además `dist/contexto/AGENTS.md` a la raíz del repo (las reglas del equipo), los cuatro archivos del mapa (`REPOSITORIOS.md`, `repositorios.json`, `MAPA-ECOSISTEMA.md`, `mapa-ecosistema.json`) y `CLAUDE.md` si usas Claude Code.

**5. Rutas (solo la primera vez).** El agente te pregunta cuatro rutas y las guarda en `redmine/config-agentes.md`:
- `ALE_ERP`: carpeta `app` del repo ERP activo (según `REPOSITORIOS.md`: `aleerp-frontend-international` = ERP Internacional, `sinergiaerp-frontend` = Ale ERP)
- `ALE_HIS`: raíz del proyecto HIS (la que contiene `frontend/` y `backend/`)
- `REDMINE`: dónde dejaste la carpeta `redmine/`
- `EXCEL`: tu `plantilla_plan_sprints.xlsx`

**6. Úsalo en el día a día.**
- **Agentes**: `@sinergia-manager <épica>` para mapear y validar, `@sinergia-lider <HU>` para poner al equipo a trabajar, roles sueltos (`@sinergia-dev`, `@sinergia-qa`, `@sinergia-uiux`, `@sinergia-sec`) y transversales (`@sinergia-hu`, `@sinergia-flujo`, `@sinergia-auditor`, `@sinergia-registro`).
- **Redmine**: en la carpeta `redmine/`, `./redmine.sh leer-hu <id>` descarga la HU; `crear-tareas`, `crear-bugs` y `registrar-tiempos` simulan y, con `--ejecutar`, envían a Redmine (Windows: `.\redmine.cmd`).
- **Base de datos**: `./bd.sh probar` comprueba la conexión; `./bd.sh consulta <archivo.sql>` corre consultas de solo lectura.

**Verifica que todo funciona:** `npm run eval` corre los 8 casos golden; deben pasar todos.

## Roles: front, back y fullstack

El repo cubre los tres roles de desarrollador. Cada uno tiene agente, herramientas y flujo. Dos limitaciones deliberadas:

- **La base de datos es solo lectura**: ningún rol aplica migraciones (`INSERT/UPDATE/DELETE/ALTER/CREATE/DROP`). El backend propone los cambios en `DB-<HU>-*.md` (SQL + reversa + verificación) y los ejecuta un responsable de BD. Es por seguridad: datos de pacientes y producción están prohibidos.
- **`@sinergia-hu` por ahora asume frontend** (la pregunta de alcance está desactivada). Para backend o fullstack usa **`@sinergia-flujo`**, que sí pregunta alcance en la etapa 0.

El stack está orientado a Ale ERP / Ale HIS (Angular + Spring Boot/NestJS + PostgreSQL), no es genérico.

| Rol | Qué ofrece | Herramientas | Limitación |
|---|---|---|---|
| **Frontend** | `@sinergia-hu`, `@sinergia-flujo` (Figma→código), `@sinergia-dev` Angular, `@sinergia-qa` Karma/Jest, `@sinergia-uiux`, `@sinergia-sec` | node, git, psql, Chrome, python+openpyxl, LibreOffice | — |
| **Backend** | `@sinergia-flujo` (alcance backend, contrato API, análisis BD), `@sinergia-dev` Spring Boot/NestJS, `@sinergia-qa` JUnit/Jest, `@sinergia-sec` | node, git, psql, Java 21, python | BD solo lectura: migraciones se proponen, no se aplican |
| **Fullstack** | `@sinergia-flujo` full stack (contrato API + frontend + backend), `@sinergia-dev` ambos | todas | `@sinergia-hu` asume frontend → usa `@sinergia-flujo` |

### Frontend
1. `@sinergia-hu <HU>` → lee la HU, documenta, propone tareas frontend y valida listas (`prv_listas_elementos`).
2. `@sinergia-lider <HU>` → ordena al equipo; o directo `@sinergia-flujo <HU>` si tienes Figma (8 etapas con aprobaciones).
3. `@sinergia-uiux` (diseño) → `@sinergia-dev` (Angular: componentes, reactive forms, RxJS, rutas) → `@sinergia-qa` (Karma/Jest) → `@sinergia-sec` (XSS, `innerHTML`, `bypassSecurityTrust`).
4. `@sinergia-auditor` (cierre) → `@sinergia-registro` (tiempos en el Excel).

### Backend
1. `@sinergia-flujo <HU>` con alcance **backend** → etapa 0 pregunta microservicio/módulo (NestJS o Spring Boot) y carpeta; etapa 3b analiza tablas, columnas y FK (solo lectura); etapa 5 crea el contrato de API (`API-<HU>-*.md`).
2. `@sinergia-dev` → controladores, servicios, DTOs, validaciones, repositorios; las migraciones van en `docs/epics/<epic>/DB-<HU>-*.md` (propone, **no aplica**).
3. `@sinergia-qa` → JUnit (Spring Boot) / Jest (NestJS) + integración de endpoints; `@sinergia-sec` → control de acceso por rol, OWASP, minimización de datos clínicos.
4. `@sinergia-auditor` → `@sinergia-registro`.

### Fullstack
1. `@sinergia-flujo <HU>` con alcance **full stack** → crea el contrato de API (etapa 5), analiza BD y cubre frontend + backend.
2. `@sinergia-dev` en HU full-stack: define primero el contrato del endpoint (método, ruta, request, response, errores) en `API-<HU>-*.md`, luego implementa backend y frontend contra ese contrato.
3. `@sinergia-qa`, `@sinergia-sec`, `@sinergia-auditor`, `@sinergia-registro` igual que arriba.

**Transversal (todos):** Redmine (`leer-hu`, `crear-tareas`, `crear-bugs`, `registrar-tiempos` con `--ejecutar`) y BD (`bd.sh probar` / `consulta <archivo.sql>`, solo lectura). Los agentes **no hacen commit**: tú revisas y subes el código.

## Reglas clave

- **Base de datos solo lectura**: `bd.mjs` solo consulta (`prv_listas_*` + `information_schema`/`pg_catalog`), solo desarrollo; una consulta no permitida sale con código **6** antes de conectar.
- **Credenciales centralizadas** en `redmine/.env` (gitignored): `REDMINE_API_KEY`, `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD`. Nunca van al chat ni al repo.
- **Los agentes no hacen commit**: tú revisas y subes el código.
- **Datos de pacientes**: prohibidos. Solo datos de prueba inventados.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | OK |
| 1 | Error |
| 2 | Falta algo |
| 3 | Falta herramienta SQL |
| 4 | Falta configurar |
| 5 | No conecta |
| 6 | Consulta no permitida |

## Documentación

- **`LEEME.md`** — qué hace cada agente, comandos de Redmine, listas que bloquean una HU, flujo de un día normal, SDK/build/evals.
- **`INSTALACION.md`** — instalación paso a paso (Claude, Claude Code, Codex, OpenCode, Hermes), opciones A–D.
- **`redmine/IDS-REDMINE.md`** — IDs de proyectos, trackers, sprints y actividades.
- **`redmine/AGENTE-TIEMPOS-REDMINE.md`** — guía de tiempos.
- **`docs/diagramas/`** — diagramas de los flujos de trabajo:
  - `Diagrama_Manager.drawio.html` — flujo de @sinergia-manager (17 pasos)
  - `Diagrama_Flujo_HU.drawio.html` — flujo de @sinergia-flujo (17 pasos)
  - `Diagrama_Flujo_Analista.drawio.html` — flujo de @sinergia-flujo-analista (9 pasos)
  - `Diagrama_QA_Integral.drawio.html` — flujo de @sinergia-qa-integral (26 pasos)

## Herramientas

Cada agente necesita (lista editable en `redmine/herramientas.txt`): Node ≥ 20.19, git, psql, Java 21, Chrome/Chromium, Python ≥ 3.8 con openpyxl, LibreOffice. `preparar.sh` / `preparar.ps1` revisa e instala lo que falte.

---

Dudas o mejoras: escríbele a Camilo Olea.