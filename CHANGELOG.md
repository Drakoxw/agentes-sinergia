# Changelog

Los cambios notables del kit se documentan aquí. El build compara la versión de
`package.json` con la última registrada en `logs/version-state.json` y, si cambió,
informa estos cambios y cómo actualizar en cada arnés.

## [1.6.0] — 2026-12-31

### Customizaciones del usuario (apartado controlado, local)
- Nueva carpeta `customizaciones/` (raíz del kit): el usuario sube ahí ajustes/extensiones de skills, agentes y herramientas (`.md`, `.ps1`, scripts). Está **gitignoreada** (locales, no se suben); solo `customizaciones/README.md` se conserva en el repo.
- Gobernanza en `AGENTS.md` (§11) + árbol del proyecto (§2): **cada agente/herramienta revisa `customizaciones/`** y aplica los ajustes que correspondan a su tarea; si no hay ajuste, usa las reglas por defecto (anti-invención).
- `build.py`: `dist/contexto/AGENTS.md` (copia portable) incluye la sección "Customizaciones del usuario".
- `build.py` inyecta en el cuerpo de **cada agente** (las 4 variantes + subagentes) la definición de dónde buscar: carpeta `customizaciones/` + convención de archivos (`<tema>-<herramienta>.md`, `<acción>.ps1`); anti-invención si no hay archivo.
- Ejemplos copiados al apartado: `metodologia-tiempos-redmine.md` (metodología de tiempos Redmine, la usa `@sinergia-registro`) y `listar-commits.ps1` (extensión de la herramienta Redmine).
- `build.py` limpia `dist/` y `agentes/` antes de construir: no se arrastran zips/carpetas de nombres viejos (prefijos pendientes); toda salida se regenera con el prefijo `sinergia-`.

### Cómo actualizar en cada arnés
- **Claude**: vuelve a subir `dist/claude/plugin-skill.zip`.
- **Codex / OpenCode / Hermes**: reinstala desde `dist/<arnes>/skills/sinergia-*`.

## [1.5.0] — 2026-12-31

### Flujo interactivo en 4 agentes (skill conversacional)
- `sinergia-manager`, `sinergia-flujo`, `sinergia-flujo-analista`, `sinergia-qa-integral` marcados como `interactive: true` en su manifest.
- Nota "Modo de ejecución" en sus SKILL.md: la skill maneja el flujo conversacional con aprobaciones 🔒; el subagente solo trabajo autónomo (rebota en preguntas).
- `build.py`: el listado por arnés y el build-report marcan los agentes interactivos ("usa la skill para el flujo conversacional"); el subagente lleva nota de flujo interactivo en su descripción.
- `AGENTS.md` (dist/contexto): sección "Agentes con flujo interactivo".
- `INSTALACION.md`: `sinergia-qa-integral` añadido a la lista de skills con aprobaciones + nota interactiva.

### Cómo actualizar en cada arnés
- **Claude**: vuelve a subir `dist/claude/plugin-skill.zip`. Skills: `/skill:sinergia-<agente>`; subagentes: `@sinergia-<rol>`.
- **Codex**: reinstala los skills desde `dist/codex/skills/sinergia-*`. Invocación: `$sinergia-<agente>` o `/skills`.
- **OpenCode / Hermes**: reinstala desde `dist/<arnes>/skills/sinergia-*`. Invocación: escribe `@sinergia-<trigger>` (auto-carga por relevancia).

## [1.4.0] — 2026-12-31

### Nomenclatura (cambio importante para los usuarios)
- Todos los agentes, skills y subagentes llevan el prefijo `sinergia-`.
- Triggers: `@sinergia-*` (equipo: `@sinergia-dev/@sinergia-qa/@sinergia-uiux/@sinergia-sec`).
- Plugin de Claude renombrado de `agentes-sinergia` a `skill` → invocación `/skill:<agente>`.
- Carpetas alineadas al sufijo del trigger: `sinergia-analista-hu`→`sinergia-hu`, `sinergia-flujo-hu`→`sinergia-flujo`.
- Subagentes: nombre = rol con prefijo (sin excepciones; el prefijo garantiza ≥3 caracteres).
- Manager disponible como subagente (`@sinergia-manager`) y skill conversacional (`/skill:sinergia-manager`).

### Cómo actualizar en cada arnés
- **Claude**: vuelve a subir `dist/claude/plugin-skill.zip` (Plugins → Subir plugin). Skills: `/skill:sinergia-<agente>`; subagentes: `@sinergia-<rol>`.
- **Codex**: reinstala los skills desde `dist/codex/skills/sinergia-*`. Invocación: `$sinergia-<agente>` o `/skills`.
- **OpenCode / Hermes**: reinstala desde `dist/<arnes>/skills/sinergia-*`. Invocación: escribe `@sinergia-<trigger>` (auto-carga por relevancia).