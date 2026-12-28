# Software Factory SDK — Tecnologías Sinergia

SDK de IA para la empresa: **7 agentes portables** + herramienta **Redmine** + generador de variantes. Trabaja las HU de **Ale ERP** y **Ale HIS** desde la lectura en Redmine y el diseño en Figma hasta el código probado, con registro de tiempos.

> La IA propone y tú decides. Ningún agente sube código; los tiempos solo se envían a Redmine cuando tú confirmas.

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
├─ contratos/           esquema-manifest.json · codigos.json · herramientas.json
├─ evals/               eval.py + casos/ (8 golden)
├─ redmine/             bd.mjs (SQL solo lectura) · preparar.sh/.ps1 · CLI · panel
├─ dist/                salida de build (ignorada por git)
├─ LEEME.md             qué hace cada agente (detallado)
├─ INSTALACION.md       instalación paso a paso (Windows/Linux/macOS)
├─ package.json         scripts npm + versión semver
└─ Plan_Sprints.xlsx    Excel del sprint
```

## Los agentes

| Agente | Trigger | Para qué |
|---|---|---|
| `manager` | `@manager` | Mapea la épica, valida bloqueantes y listas contra la BD; coordina al equipo |
| `lider` | `@lider` | Pone a trabajar al equipo en orden (análisis, UI/UX, dev, pruebas, seguridad, auditoría) |
| `equipo` | `@dev` `@qa` `@uiux` `@sec` | Roles sueltos que siguen las reglas del equipo |
| `analista-hu` | `@hu` | Lee y documenta la HU, propone tareas y las agrega al plan del Excel |
| `flujo-hu-figma` | `@flujo` | Lleva la HU de Figma al código en 8 etapas con 2 aprobaciones; analiza BD y contrato de API |
| `auditor` | `@auditor` | Revisa si lo hecho se desvía de la HU, el plan o las convenciones |
| `registro` | `@registro` | Anota horas en la bitácora del Excel y prepara el envío a Redmine |

Jerarquía de coordinación: **@manager** (épica) → **@lider** (HU) → **equipo** (`@dev`/`@qa`/`@uiux`/`@sec`); los transversales `@hu`, `@flujo`, `@auditor` y `@registro` apoyan según la tarea.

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

Copia además `dist/contexto/AGENTS.md` a la raíz del repo (las reglas del equipo); `CLAUDE.md` si usas Claude Code.

**5. Rutas (solo la primera vez).** El agente te pregunta cuatro rutas y las guarda en `redmine/config-agentes.md`:
- `ALE_ERP`: carpeta `app` del frontend de Ale ERP
- `ALE_HIS`: raíz del proyecto Ale HIS
- `REDMINE`: dónde dejaste la carpeta `redmine/`
- `EXCEL`: tu `Plan_Sprints.xlsx`

**6. Úsalo en el día a día.**
- **Agentes**: `@manager <épica>` para mapear y validar, `@lider <HU>` para poner al equipo a trabajar, roles sueltos (`@dev`, `@qa`, `@uiux`, `@sec`) y transversales (`@hu`, `@flujo`, `@auditor`, `@registro`).
- **Redmine**: en la carpeta `redmine/`, `./redmine.sh leer-hu <id>` descarga la HU; `crear-tareas` y `registrar-tiempos` simulan y, con `--ejecutar`, envían a Redmine (Windows: `.\redmine.cmd`).
- **Base de datos**: `./bd.sh probar` comprueba la conexión; `./bd.sh consulta <archivo.sql>` corre consultas de solo lectura.

**Verifica que todo funciona:** `npm run eval` corre los 8 casos golden; deben pasar todos.

## Roles: front, back y fullstack

El repo cubre los tres roles de desarrollador. Cada uno tiene agente, herramientas y flujo. Dos limitaciones deliberadas:

- **La base de datos es solo lectura**: ningún rol aplica migraciones (`INSERT/UPDATE/DELETE/ALTER/CREATE/DROP`). El backend propone los cambios en `DB-<HU>-*.md` (SQL + reversa + verificación) y los ejecuta un responsable de BD. Es por seguridad: datos de pacientes y producción están prohibidos.
- **`@hu` por ahora asume frontend** (la pregunta de alcance está desactivada). Para backend o fullstack usa **`@flujo`**, que sí pregunta alcance en la etapa 0.

El stack está orientado a Ale ERP / Ale HIS (Angular + Spring Boot/NestJS + PostgreSQL), no es genérico.

| Rol | Qué ofrece | Herramientas | Limitación |
|---|---|---|---|
| **Frontend** | `@hu`, `@flujo` (Figma→código), `@dev` Angular, `@qa` Karma/Jest, `@uiux`, `@sec` | node, git, psql, Chrome, python+openpyxl, LibreOffice | — |
| **Backend** | `@flujo` (alcance backend, contrato API, análisis BD), `@dev` Spring Boot/NestJS, `@qa` JUnit/Jest, `@sec` | node, git, psql, Java 21, python | BD solo lectura: migraciones se proponen, no se aplican |
| **Fullstack** | `@flujo` full stack (contrato API + frontend + backend), `@dev` ambos | todas | `@hu` asume frontend → usa `@flujo` |

### Frontend
1. `@hu <HU>` → lee la HU, documenta, propone tareas frontend y valida listas (`prv_listas_elementos`).
2. `@lider <HU>` → ordena al equipo; o directo `@flujo <HU>` si tienes Figma (8 etapas con aprobaciones).
3. `@uiux` (diseño) → `@dev` (Angular: componentes, reactive forms, RxJS, rutas) → `@qa` (Karma/Jest) → `@sec` (XSS, `innerHTML`, `bypassSecurityTrust`).
4. `@auditor` (cierre) → `@registro` (tiempos en el Excel).

### Backend
1. `@flujo <HU>` con alcance **backend** → etapa 0 pregunta microservicio/módulo (NestJS o Spring Boot) y carpeta; etapa 3b analiza tablas, columnas y FK (solo lectura); etapa 5 crea el contrato de API (`API-<HU>-*.md`).
2. `@dev` → controladores, servicios, DTOs, validaciones, repositorios; las migraciones van en `docs/epics/<epic>/DB-<HU>-*.md` (propone, **no aplica**).
3. `@qa` → JUnit (Spring Boot) / Jest (NestJS) + integración de endpoints; `@sec` → control de acceso por rol, OWASP, minimización de datos clínicos.
4. `@auditor` → `@registro`.

### Fullstack
1. `@flujo <HU>` con alcance **full stack** → crea el contrato de API (etapa 5), analiza BD y cubre frontend + backend.
2. `@dev` en HU full-stack: define primero el contrato del endpoint (método, ruta, request, response, errores) en `API-<HU>-*.md`, luego implementa backend y frontend contra ese contrato.
3. `@qa`, `@sec`, `@auditor`, `@registro` igual que arriba.

**Transversal (todos):** Redmine (`leer-hu`, `crear-tareas`, `registrar-tiempos` con `--ejecutar`) y BD (`bd.sh probar` / `consulta <archivo.sql>`, solo lectura). Los agentes **no hacen commit**: tú revisas y subes el código.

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

## Herramientas

Cada agente necesita (lista editable en `redmine/herramientas.txt`): Node ≥ 20.19, git, psql, Java 21, Chrome/Chromium, Python ≥ 3.8 con openpyxl, LibreOffice. `preparar.sh` / `preparar.ps1` revisa e instala lo que falte.

---

Dudas o mejoras: escríbele a Camilo Olea.