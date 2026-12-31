# AGENTS.md — Reglas del kit Sinergia Software Factory

> Documento de gobernanza del SDK. Su purpose: que **ningún agente invente nada**. Todos los agentes trabajan con datos reales (Redmine, base de datos de solo lectura, Figma, Excel), preguntan cuando dudan y citan sus fuentes. La IA propone; el humano decide.

## 1. Para qué sirve el SDK

- Agentes de IA portables a 4 arneses: Claude Code, Codex, OpenCode y Hermes.
- CLI de Redmine (leer HU, crear tareas, registrar tiempos) y SQL de solo lectura (`bd.mjs`).
- Trabajan las HU de Sinergia (ERP Internacional / Ale ERP y Ale HIS) desde la lectura en Redmine hasta el código probado.
- **Los agentes nunca hacen commit, nunca despliegan, nunca mutan la base de datos.** Los tiempos solo se envían a Redmine cuando el humano confirma.

## 2. Cómo se organiza el proyecto

```
.
├─ src/agentes/         fuente única: cada agente = SKILL.md + manifest.yaml
├─ src/qa/              herramienta QA: llenar_evidencia.py (casos + evidencia por HU)
├─ src/esquema.py       validador de manifiestos/repos/mapa (sin dependencias)
├─ src/telemetria.py    telemetría local (logs/telemetry.json)
├─ build.py             valida esquemas y construye dist/ + zips por arnés
├─ contratos/           contratos: esquema-manifest, repositorios, mapa-ecosistema, codigos, herramientas
├─ evals/               evals golden (eval.py + casos/)
├─ redmine/             herramientas Redmine: bd.mjs, preparar.sh/.ps1, CLI, .env (gitignored)
├─ docs/diagramas/      diagramas de flujos + generar_diagramas.py (npm run diagramas)
├─ tests/               tests unitarios (build, repositorios, redmine, preparar, codigos, evidencia)
├─ dist/                salida de build (ignorada por git)
├─ agentes/             zips por agente (salida de build)
├─ temp/                carpeta temporal: archivos generados que no se guardan en el repo (ignorada por git)
├─ customizaciones/     ajustes del usuario (gitignoreado): .md/.ps1 que extensionan herramientas; cada agente los revisa
├─ README.md            uso, roles y flujos (para humanos)
├─ LEEME.md             qué hace cada agente (detallado)
├─ INSTALACION.md       instalación por arnés
└─ AGENTS.md            este documento: reglas y organización
```

Reglas de organización:

- **`src/agentes/` es la fuente única**: nunca edites `dist/` ni los zips a mano; los genera `build.py`.
- **Los contratos en `contratos/`** son la fuente de verdad (repositorios, mapa, códigos, esquemas). Para ampliar el mapa, edita el JSON y corre `npm run build`.
- **Los diagramas en `docs/diagramas/`** se generan desde los `SKILL.md`: si modificas un flujo, regenera (`npm run diagramas`). El CI verifica que no haya drift.
- **Las credenciales solo van en `redmine/.env`** (gitignored). Nunca en el chat, nunca en el repo.
- **`temp/` es la carpeta temporal**: todo archivo generado transitorio (capturas, intermedios, salidas desechables) se escribe ahí; nunca en la raíz ni en el repo. Está gitignoreada (solo `.gitkeep` se conserva). Excepción: los reportes de `@sinergia-qa-integral` son entregables y van a la carpeta que elija el usuario (por defecto, su escritorio).
- `dist/contexto/AGENTS.md` es la **copia portable** que `build.py` genera para los repos objetivo (jerarquía + repos); este `AGENTS.md` de la raíz es la **gobernanza del SDK**.

## 3. Agentes y jerarquía

| Nivel | Agente | Trigger | Responsabilidad |
|---|---|---|---|
| 0 | manager | `@sinergia-manager` | Mapea y valida la épica; bloqueantes, listas, campos nuevos; coordina al equipo |
| 1 | lider | `@sinergia-lider` | Pone a trabajar al equipo en una HU en orden |
| 2 | equipo | `@sinergia-dev` `@sinergia-qa` `@sinergia-uiux` `@sinergia-sec` | Roles sueltos que siguen las reglas del equipo |
| null | analista-hu | `@sinergia-hu` | Lee y documenta la HU; propone tareas en el Excel |
| null | flujo-hu | `@sinergia-flujo` | Lleva la HU de Figma a código en 8 etapas con aprobaciones |
| null | flujo-analista | `@sinergia-flujo-analista` | Orquesta el equipo de análisis + QA en 3 fases (paralelo a @sinergia-manager y @sinergia-flujo) |
| null | qa-integral | `@sinergia-qa-integral` | Última muralla antes de producción: cobertura 100%, evidencia, visto bueno de deploy |
| null | auditor | `@sinergia-auditor` | Revisa que lo hecho no se desvíe de la HU, el plan o las convenciones |
| null | registro | `@sinergia-registro` | Anota tiempos en el Excel; prepara el envío a Redmine |
| — | preanalisis, rfp, diseno, diagrama, dbml, qa-plan, qa-auto | sus `@` | Agentes utilitarios del equipo de análisis y QA |

Orden de coordinación: **@sinergia-manager** (épica) → **@sinergia-lider** (HU) → **equipo** (`@sinergia-dev`/`@sinergia-qa`/`@sinergia-uiux`/`@sinergia-sec`). Los transversales (`@sinergia-hu`, `@sinergia-flujo`, `@sinergia-auditor`, `@sinergia-registro`, `@sinergia-flujo-analista`, `@sinergia-qa-integral`) apoyan según la tarea.

## 4. Reglas de los flujos

### @sinergia-manager (épica)
1. Lee la épica y sus HU en Redmine (`leer-hu`); los campos **Ámbito de aplicación** y **Tipo de historia** vienen del `.json` de Redmine.
2. Valida cada HU: criterios numerados, alcance, campos nuevos, listas (`prv_listas_*` en BD de solo lectura) y bloqueantes.
3. Construye la tabla de bloqueantes (🔴 bloquea / 🟡 riesgo / 🟢 sin bloqueantes) antes de mapear.
4. No supongas nombres de métodos, ubicación de la HU (front/back) ni diseño de endpoints: **pregunta al desarrollador**.
5. Coordina con aprobación: el desarrollador decide el orden y qué agente continúa.

### @sinergia-flujo (HU de Figma a código)
1. 8 etapas (0–8); las etapas 5, 6 y 7 tienen **aprobaciones explícitas** (🔒): el agente se detiene y espera al humano.
2. La etapa 0 pregunta el alcance (frontend/backend/fullstack).
3. La etapa 3b analiza tablas/columnas/FK en solo lectura (`prv_listas_*` + `information_schema`/`pg_catalog`).
4. La etapa 5 genera el contrato API `API-<HU>-*.md` en el repo del backend; el front solo lo consume (si no existe → bloqueante "Contrato de API pendiente").
5. Antes de tocar código: `git checkout develop` + `git pull` y rama nueva desde `develop` con prefijo de la épica `<id-epica>/<slug>`; **nunca commitear directo en `develop`**.

### @sinergia-flujo-analista (equipo de análisis + QA)
1. 3 fases: análisis (`@sinergia-preanalisis`, `@sinergia-rfp`, `@sinergia-diseno`, `@sinergia-diagrama`, `@sinergia-dbml`), calidad (`@sinergia-qa-plan`, `@sinergia-qa-auto`), desarrollo (`@sinergia-flujo`, `@sinergia-auditor`).
2. Cada fase tiene **aprobación humana** (líder de análisis, PO, líder de QA): ninguna fase avanza sin aprobación.
3. Corre en paralelo a @sinergia-manager y @sinergia-flujo; coordina retroalimentación antes de avanzar.

### @sinergia-qa-integral (última muralla antes de producción)
1. **Responsabilidad: visto bueno o bloqueo del deploy a producción.** Ninguna HU ni épica sale a producción sin pasar por aquí. No hay tercera opción.
2. Cobertura no negociable: **cada input/campo/validación/botón/mensaje → al menos una feature E2E**; **cada línea de la HU** (criterios/SDD) cubierta; **100% de cobertura por HU**; pruebas agrupadas por épica (`test:e2e:epic-<id>`) y luego por HU (`test:e2e:us-<id>`).
3. Evidencia por HU en el formato establecido (plantilla `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx`): hoja "Casos de pruebas" (`CP-NNN`, `PASO/FALLO`) y hoja "Evidencia" (capturas). Herramienta: `src/qa/llenar_evidencia.py`.
4. Si un requerimiento no tiene feature, un CP está en `FALLO` o falta evidencia → **BLOQUEO**: lista exactamente qué falta y quién lo resuelve.
5. **Siempre un reporte Excel por HU** (también en épicas y si todo pasa). Evidencia: filas de 10 cm de alto, imágenes de hasta 17 × 10 cm (ancho × alto). Pregunta dónde guardarlos (por defecto, el escritorio) y los ordena en `Epica-<id>/`.
6. Alerta al usuario de los fallos y ofrece crear los bugs en la HU (`crear-bugs`); **solo los crea con autorización explícita**, tras mostrar el borrador simulado.
7. El visto bueno es una recomendación trazable; **el desarrollador decide el deploy**.

## 5. Ámbito de aplicación (scope)

Todos los flujos deben reconocer y tener en cuenta el **Ámbito de aplicación** de la HU/épica (campo de Redmine): el rendering de formularios puede ser distinto en cada ámbito.

| Ámbito | Repositorio | Características |
|---|---|---|
| **ERP Internacional** | `aleerp-frontend-international` | Versión internacional, campos específicos por país, multi-país |
| **ERP Legacy** | `sinergiaerp-frontend` + `sinergiaerp-backend-full` | Versión base/legada, codependiente, no mezclar con otros proyectos |
| **HIS** | `his-frontend-v2` + microfronts | Shell + microfronts por funcionalidad (odontología, financial, transversales) |

**Regla**: antes de coordinar o generar código/pruebas/evidencia, **identifica el ámbito** y adapta el rendering y los selectores a ese ámbito. Ejemplo: una HU de facturación renderiza distinto en ERP Internacional (campos USA) vs ERP Legacy (campos Colombia) vs HIS (microfront financial). Nunca asumas un único rendering entre ámbitos.

## 6. Reglas anti-invención (ningún agente inventa nada)

1. **Solo datos reales**: HU desde Redmine (`leer-hu`), listas desde BD de solo lectura (`prv_listas_*` + `information_schema`/`pg_catalog`), diseño desde Figma, plan desde Excel. Nunca inventes IDs, campos, listas, criterios ni endpoints.
2. **Pregunta, no supongas**: rutas (`ALE_ERP`, `ALE_HIS`, `REDMINE`, `EXCEL`), nombres de métodos, ubicación de la HU, diseño de endpoints, orden de los desarrolladores. Si dudas, pregunta en un solo mensaje.
3. **Cita tus fuentes**: cada afirmación se traza a su origen (HU #id, tabla.columna, id de lista, frame de Figma, ruta de archivo).
4. **Campos nuevos**: si un campo obligatorio no existe, márcalo como **Campo nuevo** y propón dónde agregarlo; nunca inventes campos que ya existen; si requiere confirmación del PO, agrégalo a **Dudas PO**.
5. **Listas faltantes**: una lista `Falta` o `Incompleta` bloquea la HU; propone una tarea aparte, no la mezcles con la tarea de front.
6. **Sin resultados fabricados**: la evidencia viene de ejecución real (capturas de Playwright, resultados de consultas reales). Nunca sintetices salidas esperadas ni evidencias.
7. **Datos de prueba**: para pruebas usa solo datos inventados, nunca datos reales de pacientes.

## 7. Reglas de seguridad

- **Base de datos de solo lectura**: `bd.mjs` solo ejecuta `SELECT`/`WITH` sobre `prv_listas_*` y `information_schema`/`pg_catalog`; las mutaciones (`INSERT`/`UPDATE`/`DELETE`/`ALTER`/`CREATE`/`DROP`) salen con código **6** antes de conectar. Validación todo-o-nada.
- **Solo desarrollo, nunca producción**: la herramienta verifica `esProduccion` y rechaza producción.
- **Datos de pacientes**: prohibidos. Nunca leas, muestres ni uses datos reales de pacientes.
- **Credenciales**: API key de Redmine y contraseña de la BD solo en `redmine/.env` (gitignored). Nunca en el chat, nunca en el repo, nunca las pidas en el chat. Nunca abras ni muestres `.env`.
- **Sin commits**: los agentes nunca hacen commit ni push; el humano revisa y sube el código.
- **Sin deploy**: el visto bueno de qa-integral es una recomendación; el deploy lo decide el humano.

## 8. Herramientas

| Herramienta | Para qué | Códigos de salida |
|---|---|---|
| `redmine/bd.mjs` (`bd.sh`/`bd.cmd`) | SQL de solo lectura en BD de desarrollo | 0 ok · 1 error · 3 falta herramienta SQL · 4 falta configurar · 5 no conecta · 6 consulta no permitida |
| `redmine/redmine.mjs` (`redmine.sh`/`.cmd`) | Leer HU, crear tareas y bugs, registrar tiempos | `--ejecutar`/`-Ejecutar` solo envía a Redmine cuando el humano confirma |
| `src/qa/llenar_evidencia.py` | Casos + evidencia por HU (formato Excel) | 0 ok · 1 error de uso · 2 falta algo |
| `redmine/preparar.sh`/`.ps1` | Verificar/instalar herramientas por arnés | 0 listo · 1 error de uso · 2 falta algo |
| `build.py` | Valida esquemas, construye `dist/` + zips por arnés | Aborta si un esquema falla (exit 1) |
| `docs/diagramas/generar_diagramas.py` | Genera diagramas de flujos desde `SKILL.md` | Regenera al cambiar un flujo (`npm run diagramas`) |

## 9. Cómo ampliar el kit

1. **Agente nuevo**: crea `src/agentes/<nombre>/SKILL.md` + `manifest.yaml`. Campos requeridos: `name`, `trigger`, `level`, `role`, `category`, `tags`. `category` usa el enum en inglés: `orchestrator`, `management`, `execution`, `analysis`, `quality`, `support` (nunca en español). `name` casa con `^[a-z][a-z0-9-]*$`; `trigger` casa con `^(@[a-z0-9-]+)(/@[a-z0-9-]+)*$`; `tags` exige al menos un string no vacío.
2. **Build**: `npm run build` valida esquemas y genera `dist/` + zips. Nunca edites `dist/` a mano.
3. **Diagrama**: si es un flujo, agrega un `parse_*` en `docs/diagramas/generar_diagramas.py` e inclúyelo en `main()`; regenera con `npm run diagramas` (el CI verifica drift).
4. **Documentación**: todo flujo nuevo debe aparecer en `README.md`, `LEEME.md` e `INSTALACION.md`.
5. **Tests**: las aserciones por conteo se rompen al agregar agentes; actualízalas. `tests/test_repositorios.py` exige los 7 agentes core (`manager`, `lider`, `equipo`, `analista-hu`, `flujo-hu`, `auditor`, `registro`) reflejando catálogo/mapa.
6. **Verificación antes de cerrar**: `npm run build` y `npm run test` deben pasar (exit 0). Evals golden: `npm run eval`.

## 10. Reglas transversales (todos los agentes)

- Componentes compartidos: `validation-errors`, `app-advanced-products-services-search`, `app-dropdown-list-elements`, `app-modal-third-party-search`.
- **Nunca uses `*` para marcar campos obligatorios**: usa `Validators.required`.
- Todo texto con i18n.
- Escribe las pruebas antes del código.
- No toques código fuera de la HU sin aprobación.
- Cambios de BD se proponen en `DB-<HU>-*.md`; nunca se aplican.
- Respuestas en español.

## 11. Customizaciones del usuario

- **`customizaciones/`** (raíz del kit): el usuario sube ahí sus ajustes/preferencias de skills, agentes y herramientas (`.md`, `.ps1`, scripts). Están **gitignoreados** (locales, no se suben al repo).
- **Regla:** cada agente/herramienta debe revisar `customizaciones/` antes de actuar y aplicar los ajustes del usuario que correspondan a su tarea. Ejemplos: `@sinergia-registro` usa `customizaciones/metodologia-tiempos-redmine.md` para anotar tiempos; la herramienta Redmine puede usar `customizaciones/listar-commits.ps1`.
- **Anti-invención:** si no existe un archivo de ajuste para la tarea, actúa con las reglas por defecto del kit; nunca inventes ajustes.
- El `customizaciones/README.md` documenta la convención (sí se conserva en el repo); el resto de archivos de ajuste son locales (gitignoreados).