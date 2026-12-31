# Customizaciones del usuario

Carpeta donde el usuario mantiene sus **ajustes y preferencias** de skills, agentes y herramientas del kit (p. ej. extensiones de la herramienta Redmine).

## Cómo se usa
- El usuario sube aquí archivos de ajuste: `.md` (metodología, convenciones, preferencias), `.ps1`/scripts (extensiones de herramientas), etc.
- Estos archivos son **locales**: están **gitignoreados**, no se suben al repo (cada desarrollador mantiene los suyos).
- **Cada agente/herramienta revisa esta carpeta** antes de actuar y aplica los ajustes del usuario que correspondan a su tarea.
- Este `README.md` sí se conserva en el repo (documenta la convención); el resto de archivos se ignora.

## Ejemplos actuales
- `metodologia-tiempos-redmine.md` — metodología para registrar tiempos en Redmine. La usa `@sinergia-registro` al anotar tiempos.
- `listar-commits.ps1` — script para listar commits (extensión de la herramienta Redmine).

## Convención
- Un archivo por ajuste/extension. Nombre claro y temático: `<tema>-<herramienta>.md` o `<accion>.ps1`.
- Si un ajuste aplica a un agente específico, menciónalo en el nombre o contenido (p. ej. `tiempos-redmine.md` para `@sinergia-registro`).
- Los agentes NO inventan ajustes: si no existe un archivo para su tarea, actúa con las reglas por defecto del kit.