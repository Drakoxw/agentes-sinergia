# Kit de agentes de desarrollo — Tecnologías Sinergia

Equipo de agentes de IA (Claude) para trabajar las HU de **ERP Internacional / Ale ERP** y **Ale HIS**: desde la lectura de la HU en Redmine y el diseño en Figma hasta el código probado, con el registro de tiempos en el Excel del sprint y en Redmine.

La IA propone y tú decides. Ningún agente sube código, y los tiempos solo se envían a Redmine cuando tú lo confirmas.

## Casos de uso: cuándo usar @sinergia-manager vs @sinergia-flujo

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

## Qué trae

```
Kit-Agentes-Sinergia/
├─ INSTALACION.md             ← instalación paso a paso (empieza aquí)
├─ LEEME.md                    ← este archivo
├─ agentes/                    ← 7 agentes para subir a Claude (uno por .zip)
│  ├─ sinergia-manager.zip              @sinergia-manager
│  ├─ sinergia-lider.zip                @sinergia-lider
│  ├─ sinergia-equipo.zip               @sinergia-dev @sinergia-qa @sinergia-uiux @sinergia-sec
│  ├─ sinergia-hu.zip          @sinergia-hu
│  ├─ sinergia-flujo.zip       @sinergia-flujo
│  ├─ sinergia-auditor.zip              @sinergia-auditor
│  └─ sinergia-registro.zip             @sinergia-registro
├─ dist/                      ← los 7 agentes listos por plataforma (generado por build.py)
│  ├─ claude/                 ← .zip para claude.ai/plugins o ~/.claude/skills
│  ├─ codex/skills/           ← copiar a .agents/skills/ del repo
│  ├─ opencode/skills/        ← copiar a .opencode/skills/ del proyecto
│  ├─ hermes/skills/          ← copiar a la carpeta de skills de Hermes
│  └─ contexto/               ← AGENTS.md, CLAUDE.md, REPOSITORIOS.md, repositorios.json, MAPA-ECOSISTEMA.md y mapa-ecosistema.json
├─ src/agentes/               ← fuente única de los 7 agentes (SKILL.md + manifest.yaml)
├─ contratos/                 ← esquemas, catálogo de repositorios, códigos de salida y herramientas
├─ evals/                     ← casos golden de regresión (eval.py + casos/)
├─ logs/                      ← telemetría local (telemetry.json)
├─ reports/                   ← reportes de build y de evals (markdown)
├─ build.py                   ← valida esquemas y construye dist/ + zips por plataforma
├─ package.json               ← npm: versión semver + scripts build/eval/bootstrap/test
├─ redmine/                    ← herramienta de Redmine (Windows, Linux y macOS)
│  ├─ redmine.mjs              lógica común: lee HU, crea tareas y registra tiempos
│  ├─ panel.mjs / panel.html   panel local para cargar tiempos
│  ├─ descubrir-redmine.mjs    consulta los IDs de Redmine (opcional)
│  ├─ redmine-comun.mjs, redmine-plantillas.mjs   partes que comparten los anteriores
│  ├─ redmine.sh · redmine.cmd        el comando que usas: Linux y macOS · Windows
│  ├─ abrir-panel.bat · .command · .sh   abren el panel: Windows · macOS · Linux
│  ├─ lanzar.sh                busca Node en Linux y macOS (lo usan los .sh y .command)
│  ├─ *.ps1                    versión de PowerShell, respaldo para Windows sin Node
│  ├─ preparar.sh · preparar.cmd      revisa e instala las herramientas: Linux y macOS · Windows
│  ├─ herramientas.txt         qué necesita cada agente (editable)
│  ├─ bd.sh · bd.cmd · bd.mjs  consulta la base de desarrollo, solo lectura
│  ├─ .env.example             plantilla: cópiala como .env y pon tu API key
│  ├─ IDS-REDMINE.md           IDs de proyectos, trackers, sprints y actividades
│  └─ AGENTE-TIEMPOS-REDMINE.md  @tiempos: guía y agente solo de tiempos
└─ plantilla_plan_sprints.xlsx           Excel del sprint, vacío, con una fila de ejemplo
```

## Los agentes

| Agente | Para qué | Ejemplo |
|---|---|---|
| `@sinergia-manager` | Mapea la épica y valida cada HU: pone énfasis en los bloqueantes, revisa campos nuevos y verifica las listas contra la base de desarrollo; coordina a los demás agentes | `@sinergia-manager 88000` |
| `@sinergia-lider` | Pone a trabajar a todo el equipo en orden: análisis, UI/UX, desarrollo, pruebas, seguridad y auditoría | `@sinergia-lider 78797` |
| `@sinergia-dev` `@sinergia-qa` `@sinergia-uiux` `@sinergia-sec` | Roles sueltos que siguen las reglas del equipo | `@sinergia-qa revisa el formulario de ventas` |
| `@sinergia-hu` | Lee y documenta la HU en el repo (`docs/epics/…/US-<n>-….md`), propone tareas y las agrega al plan del Excel | `@sinergia-hu 78797` |
| `@sinergia-flujo` | Lleva la HU de Figma al código en 8 etapas, con 2 aprobaciones tuyas: métodos y pruebas. Analiza la base de desarrollo (bloqueantes y migraciones) y maneja el contrato de API | `@sinergia-flujo 78797` |
| `@sinergia-auditor` | Revisa si lo hecho se desvía de la HU, el plan o las convenciones | `@sinergia-auditor sprint 57` |
| `@sinergia-registro` | Anota las horas en la Bitácora del Excel y prepara el envío a Redmine | `@sinergia-registro hoy 3 h en 78797 análisis` |

Orden de coordinación (jerarquía): **@sinergia-manager** (épica) → **@sinergia-lider** (HU) → **equipo** (`@sinergia-dev`/`@sinergia-qa`/`@sinergia-uiux`/`@sinergia-sec`); los transversales `@sinergia-hu`, `@sinergia-flujo`, `@sinergia-auditor` y `@sinergia-registro` apoyan según la tarea.

Reglas que aplican todos: usar los componentes compartidos (`validation-errors`, `app-advanced-products-services-search`, `app-dropdown-list-elements`, `app-modal-third-party-search`), **no usar nunca `*` para marcar campos obligatorios**, poner todos los textos con i18n, escribir las pruebas antes del código y no tocar código fuera de la HU sin aprobación.

**Mapa del ecosistema (21 proyectos):** `contratos/repositorios.json` (URL, stack, alcance en código, ruta, puerto/prefijo, relación y `AGENTS.md` de cada repo; incluye el backend legacy `sinergiaerp-backend-full`) y `contratos/mapa-ecosistema.json` (arquitectura, puertos, RabbitMQ, a dónde apuntar según la funcionalidad, política de selección de repositorios, flujo git y puntos de importancia de la HU por rol; fuente `CONTEXTO-HIS.md`). Copias portable en `dist/contexto/`: `REPOSITORIOS.md`, `repositorios.json`, `MAPA-ECOSISTEMA.md` y `mapa-ecosistema.json`.

**Una HU o épica puede necesitar o afectar más de un proyecto/repositorio.** Antes de tocar código, los agentes arman el mapa de impacto «de dónde y a dónde apuntar» y declaran los repos origen y destino. **ERP Internacional** (`aleerp-frontend-international`) es la versión internacional de **Ale ERP** (`sinergiaerp-frontend`): no son el mismo repo.

- **ERP legacy cerrado:** `sinergiaerp-frontend` + `sinergiaerp-backend-full` son codependientes; no se mezclan con otros proyectos.
- **ERP internacional:** `aleerp-frontend-international` usa por defecto `aleerp-backend-international` y depende de `his-ms-backend-security`; pregunta si corresponde ese back o un repo más especializado. Nuevas impresiones/exportables en `his-prints-api`.
- **Ramas antes de tocar código:** pararse en `develop`, actualizarlo, crear rama con prefijo de la épica, nunca commitear directo en `develop`.
- **Contratos API (back/fullstack):** preguntar si se generan solo en los backs o también en los fronts respectivos con sus ramas.
- **HU por rol:** back no necesita diseño ni nombres de archivos del front; front no necesita migraciones.

Para ampliar el mapa, edita `contratos/` y corre `npm run build`.

## Instalación (resumen; el detalle está en `INSTALACION.md`)

### 1. Las carpetas
Copia la carpeta `redmine/` y el `plantilla_plan_sprints.xlsx` donde quieras. Los agentes no suponen ninguna ruta: **la primera vez que uses uno, te pregunta las rutas que necesita** y las guarda en su memoria y en `redmine/config-agentes.md`. Son cuatro (los ejemplos son de Windows; en Linux y macOS usa las tuyas):

| Ruta | Qué es | Ejemplo |
|---|---|---|
| `ALE_ERP` | carpeta `app` del repo ERP activo (según `REPOSITORIOS.md`: ERP Internacional o Ale ERP) | `D:\Proyectos Sinergia\Ale Erp\Frontend\aleerp-frontend-international\app` |
| `ALE_HIS` | carpeta raíz del proyecto HIS (la que tiene `frontend/` y `backend/`; no es un repo git) | `D:\Proyectos Sinergia\Proyecto His` |
| `REDMINE` | carpeta donde copiaste `redmine/` | `D:\Proyectos Sinergia\redmine` |
| `EXCEL` | tu Excel del sprint | `D:\Proyectos Sinergia\plantilla_plan_sprints.xlsx` |

Si después mueves una carpeta, dile al agente "mi carpeta de Redmine ahora es …" y él actualiza la ruta.

### 2. Sube los agentes a Claude
En Claude, abre **Plugins** en la barra lateral (`https://claude.ai/plugins`) → **Agregar** → **Subir plugin** y sube cada `.zip` de la carpeta `agentes/`, uno por uno. Después revisa que los siete queden activados. Si Camilo te los comparte, aparecen en **Compartido contigo** y tienes que activarlos.
> El paso a paso completo, con lo que debe pasar en cada paso y los problemas comunes, está en **`INSTALACION.md`**.
> ¿Usas Codex, OpenCode o Hermes? Mira la **Opción D** de `INSTALACION.md` y la carpeta `dist/` del kit: ahí vienen los mismos 7 agentes listos para cada plataforma.

### 3. Tu API key de Redmine (archivo `.env`)
1. Saca la clave: entra a `https://redmine.aleerp.com/my/account` (**Mi cuenta**). En la columna derecha, en **Clave de acceso API**, pulsa **Mostrar** (o **Restablecer** si no aparece ninguna). Son 40 caracteres.
2. En tu carpeta `redmine`, copia `.env.example` como `.env`, ábrelo con un editor de texto y reemplaza `pega_aqui_tu_api_key` por tu clave:
   ```
   REDMINE_API_KEY=0123456789abcdef0123456789abcdef01234567
   ```
   Si no haces este paso, el script crea el `.env` la primera vez que lo corras y te explica qué poner y de dónde sacarlo.
3. Prueba la conexión (necesitas Node 18 o superior; en Windows es `.\redmine.cmd yo`):
   ```
   cd "<tu carpeta redmine>"
   ./redmine.sh yo
   ```
   Debe mostrar tu nombre.

**Seguridad:** la API key equivale a tu usuario. Vive solo en tu `.env`: no la pegues en el chat, no copies el `.env` a ningún repo y no se lo pases a nadie (el kit trae un `.gitignore` que lo excluye). Los agentes tienen prohibido abrirlo y los scripts nunca escriben la clave en otro archivo. Todo trabaja como el dueño de la key, así que cada uno registra solo sus propios tiempos.

### 4. Conecta tu computador y Figma
- **Computador:** usa Claude desde la app de escritorio y conecta las carpetas de los repos, la de `redmine` y la del Excel, para que los agentes lean el código y escriban los documentos. En Codex, OpenCode o Hermes, abre la herramienta dentro de la carpeta del repo (Codex necesita un repo git) y dale acceso a `redmine` y al Excel.
- **Figma** (necesario para `@sinergia-flujo`): en Claude, **Plugins** (barra lateral) → busca **Figma** → **Conectar**, inicia sesión y verifica que puedes abrir el archivo del diseño. En Codex, OpenCode o Hermes, añade un servidor MCP de Figma (por ejemplo el MCP de Dev Mode o `figma-developer-mcp`). Si no lo conectas, `@sinergia-flujo` te explica cómo hacerlo y puede seguir con capturas de pantalla.

### 5. Ajusta lo tuyo
- **`IDS-REDMINE.md`** (en tu carpeta `redmine`): en "Tareas fijas", pon el número de tu tarea de reuniones del sprint. Cámbialo cada vez que empiece un sprint.
- **`plantilla_plan_sprints.xlsx`:** borra las filas de ejemplo de Plan y Bitácora. En la hoja Sprints, agrega los sprints que vengan y revisa las horas por día.
- **Backend:** `@sinergia-hu` asume por defecto que las tareas son de frontend. Si haces backend, díselo en el mensaje (por ejemplo, `@sinergia-hu 78797 full stack`).

## Comandos de Redmine

Ejecútalos en tu carpeta `redmine` con `./redmine.sh <acción>`. Así es en Linux y macOS. En Windows usa `.\redmine.cmd` en lugar de `./redmine.sh`, y `-Ejecutar` en lugar de `--ejecutar`.

| Acción | Qué hace | ¿Envía a Redmine? |
|---|---|---|
| `yo` | Muestra tu usuario | No |
| `mis-tareas` | Muestra tus tareas abiertas | No |
| `tiempos-dia [fecha]` | Muestra lo que registraste en un día | No |
| `leer-hu <id>` | Descarga la HU a `hu/<id>.md` para que la lean los agentes, con lo que la bloquea en Redmine y las listas que menciona; deja en `hu/<id>-listas.sql` las consultas para verificar esas listas | No |
| `sprints` | Lista los sprints del proyecto | No |
| `crear-tareas <archivo>` | Crea las tareas que propuso `@sinergia-hu` (`pendientes/tareas-*.json`) | Solo con `--ejecutar` |
| `crear-bugs <archivo>` | Crea en la HU los bugs que encontró `@sinergia-qa-integral` y tú autorizaste (`pendientes/bugs-*.json`) | Solo con `--ejecutar` |
| `registrar-tiempos <archivo>` | Carga las horas que preparó `@sinergia-registro` | Solo con `--ejecutar` |
| `revisar-agile [ids]` | Muestra el sprint y los story points de tus tareas | No |
| `actualizar-agile <archivo>` | Asigna el sprint y los story points (`pendientes/agile-*.json`) | Solo con `--ejecutar` |
| `cambiar-estado <archivo>` | Cambia el estado y el avance de las tareas (`pendientes/estados-*.json`) | Solo con `--ejecutar` |

Sin `--ejecutar`, el script solo **simula** y abre una vista en HTML con lo que haría. Revísala y, si está bien, repite el comando con `--ejecutar`.

**Panel de tiempos:** con doble clic en `abrir-panel.bat` (Windows) o `abrir-panel.command` (macOS), o con `sh abrir-panel.sh` (Linux), se abre un panel en tu navegador (`localhost`) para cargar las horas sin usar comandos. Tus ajustes se guardan en `panel-datos.json`, que es personal: no lo compartas ni lo subas al repo.

## Listas que bloquean una HU

Si una HU usa listas desplegables (tipo de documento, estado, tipo de adjunto…), sus elementos tienen que existir en la base de datos (`prv_listas_elementos`). Si no existen, la HU queda bloqueada aunque el código esté listo. Por eso:

1. `leer-hu` marca las líneas de la HU que hablan de listas y lo que la bloquea en Redmine ("bloqueada por").
2. `@sinergia-hu` (y `@sinergia-flujo` y `@sinergia-lider`) arma en el documento de la HU la tabla **Listas y bloqueos** y te da las **consultas SQL** para comprobarlo, ya llenas con los valores de la HU (también quedan en `hu/<id>-listas.sql`).
3. Si configuraste la base con `./bd.sh configurar`, el agente las corre y lee el resultado. Si no, las corres tú en DBeaver o pgAdmin y se lo pegas. Son solo `SELECT`: no cambian nada.
4. Cada valor sale como `OK`, `INACTIVO` o `NO EXISTE`. Si falta algo, el agente marca los criterios como bloqueados, agrega la duda para el PO y el riesgo, y propone una tarea aparte para crear la lista.

## Herramientas y base de datos

| Agente | Necesita |
|---|---|
| `@sinergia-manager` | Node, psql, Python con openpyxl (leer el plan) |
| `@sinergia-lider` `@sinergia-dev` | Node, git, psql, Java 21, Chrome o Chromium |
| `@sinergia-qa` | Node, git, Java 21, Chrome o Chromium |
| `@sinergia-uiux` | Node |
| `@sinergia-sec` | Node, git |
| `@sinergia-hu` | Node, psql, Python con openpyxl, LibreOffice |
| `@sinergia-flujo` | Node, git, psql, Java 21, Chrome o Chromium, conector de Figma |
| `@sinergia-auditor` | Node, git, Python con openpyxl |
| `@sinergia-registro` | Node, Python con openpyxl, LibreOffice |

La lista está en `redmine/herramientas.txt` y puedes ampliarla. Cada agente la revisa al empezar y te ofrece instalar lo que falte.

| Para… | Linux y macOS | Windows |
|---|---|---|
| Ver qué falta | `./preparar.sh` | `.\preparar.cmd` |
| Instalar lo que falta | `./preparar.sh --instalar` | `.\preparar.cmd -Instalar` |
| Bootstrap completo (herramientas + build + evals) | `./preparar.sh --evals` | — |
| Configurar la base (una vez) | `./bd.sh configurar` | `.\bd.cmd configurar` |
| Probar la conexión | `./bd.sh probar` | `.\bd.cmd probar` |
| Correr un archivo de consultas | `./bd.sh consulta hu/78797-bd.sql` | `.\bd.cmd consulta hu\78797-bd.sql` |

`bd` solo lee, solo usa desarrollo y solo permite consultar la estructura y las tablas de listas. Las credenciales de la base quedan centralizadas en el `.env` del kit (`DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD`), que está en `.gitignore`; la contraseña nunca va en el chat ni en el repo.

## Contrato de API y base de datos en `@sinergia-flujo`

- **Backend o full stack:** al aprobar los métodos, `@sinergia-flujo` crea `docs/epics/<epic>/API-<HU>-<titulo>.md` en el repo del backend. Es el contrato para que el frontend se integre: endpoints, request, response y errores con ejemplos JSON, paginación e interfaces TypeScript.
- **Solo frontend:** `@sinergia-flujo` te pregunta si ya tienes el `API-*.md`. Si no aparece, lo deja como bloqueante en la HU y trabaja con un contrato provisional y datos simulados.
- **Base de datos:** en el análisis usa la base de **desarrollo**. Lo comprueba solo con `./bd.sh probar`; si no hay conexión, te pide configurarla una vez o sigue sin ella. Con eso revisa si faltan elementos de lista, campos o tablas. Los bloqueantes quedan en la HU, en la sección "Base de datos: bloqueantes y migraciones". Si hace falta cambiar la base, crea `DB-<HU>-<titulo>.md` con el SQL propuesto, la reversa y la verificación. Ese SQL no se ejecuta solo: lo revisa el responsable de base de datos.
- `@sinergia-flujo` solo lee la base: nunca la modifica, nunca consulta producción y nunca lee datos de pacientes. No le pases la contraseña de la base por el chat.

## Flujo de un día normal

1. Te asignan una HU: corres `leer-hu 78797` y luego `@sinergia-hu 78797`. Queda documentada en el repo, con las tareas propuestas y el plan en el Excel. Si tiene listas, corres las consultas SQL que te da y le pegas el resultado.
2. Creas las tareas en Redmine con `crear-tareas`, primero en simulación y luego con `--ejecutar`.
3. La desarrollas con `@sinergia-flujo 78797`: apruebas los métodos, apruebas las pruebas, la IA implementa y tú corres las pruebas.
4. Revisas y haces el commit tú.
5. Al final del día: `@sinergia-registro` con lo que hiciste, y luego `registrar-tiempos`.
6. Para ver cómo va el sprint: `@sinergia-auditor sprint 57`.

## SDK: build, evals y telemetría

El kit se construye y se prueba desde la raíz con npm (requiere Node ≥ 20 y Python):

| Comando | Qué hace |
|---|---|
| `npm run build` | Valida los manifiestos y el catálogo de repos contra `contratos/` y construye `dist/` + zips; escribe `logs/telemetry.json` y `reports/build-report.md` |
| `npm run eval` | Corre los 8 casos golden de `evals/casos/` contra `bd.mjs` y escribe `reports/eval-report.md` |
| `npm run test` | Build + evals en un solo paso |
| `npm run bootstrap` | `preparar.sh --evals`: instala herramientas faltantes, construye y corre los evals |
| `./preparar.sh --evals` | Igual que bootstrap, pero solo en Linux/macOS |

- **Contratos** (`contratos/`): esquema de manifiestos, catálogo de repositorios (`repositorios.json` + `esquema-repositorios.json`), mapa de ecosistema (`mapa-ecosistema.json`), códigos de salida (`codigos.json`: 0 ok · 1 error · 2 falta algo · 3 falta herramienta SQL · 4 falta configurar · 5 no conecta · 6 consulta no permitida) y descripción de las herramientas (`herramientas.json`).
- **Telemetría** (`logs/telemetry.json`): registro append-only local de cada build y eval (versión, estado, conteos). Nunca sale del kit.
- **Reportes** (`reports/`): `build-report.md` y `eval-report.md`, legibles por humanos.
- **Versión**: semver en el `package.json` raíz (actualmente 1.3.3); cada registro de telemetría lleva la versión con la que se corrió.

Los evals golden usan los SQL de los POC reales (78796, 78797 y 78607). El caso de mutación (`78797-mutacion`) verifica que una consulta no permitida salga con código 6 **antes** de conectar a la base.

## Límites
- La IA puede equivocarse. Para eso están las aprobaciones, las pruebas y `@sinergia-auditor`.
- Si la HU o la base de datos no están definidas, el resultado queda parcial y el agente lo marca como duda para el PO; no la resuelve inventando.
- Trabaja solo con datos de prueba inventados. Nunca uses datos de pacientes.

Dudas o mejoras: escríbele a Camilo Olea.


## Equipo de Análisis y Calidad

El SDK incluye un equipo de análisis y calidad coordinado por @sinergia-flujo-analista:

- **@sinergia-flujo-analista**: orquesta el equipo de análisis y QA en paralelo a @sinergia-manager y @sinergia-flujo
- **@sinergia-preanalisis**: elabora documento de preanálisis
- **@sinergia-rfp**: realiza RFP (Request for Proposal)
- **@sinergia-diseno**: realiza diseño visual/técnico
- **@sinergia-diagrama**: realiza diagramas de flujo
- **@sinergia-dbml**: base de datos en DBML
- **@sinergia-qa-plan**: elabora planes de pruebas
- **@sinergia-qa-auto**: genera scripts de automatización
- **@sinergia-qa-integral**: última muralla antes de producción — da el visto bueno o el bloqueo del deploy (cobertura E2E 100% por HU + evidencia en el formato de casos de prueba). Genera siempre un Excel por HU, en la carpeta que elijas (por defecto, tu escritorio) y ordenado por épica; te avisa de los fallos y, solo si lo autorizas, crea los bugs en Redmine

Ver `docs/propuesta-equipo-analisis-calidad.md` para más detalles.
