# Brechas del proyecto

## Crítico — bloquea o arriesga

### CI/CD ✅ RESUELTO
**Antes**: No hay pipeline automatizado. `npm run test` existe, pero nada lo corre en push/PR.

**Solución**: Workflow de GitHub Actions creado en `.github/workflows/ci.yml`. Ejecuta build + evals + validación de esquemas en cada push/PR a `main`.

### Cobertura de tests ✅ RESUELTO
**Antes**: Solo hay 8 golden evals para `bd.mjs`. Faltan tests unitarios de `build.py` (esquemas inválidos), `redmine.mjs` (CLI) y `preparar.sh/.ps1`. Además solo se probaron 2 de 7 códigos de salida (0 y 6); los códigos 1, 3, 4, 5 no tienen test.

**Solución**: Tests unitarios creados en `tests/`:
- `test_build.py`: valida esquemas inválidos (name, trigger, level, category, tags)
- `test_redmine.mjs`: valida estructura CLI y archivos existentes
- `test_preparar.py`: valida estructura de preparar.sh/.ps1
- `test_codigos.py`: valida códigos de salida 1, 3, 4, 5

Todos los tests pasan (exit 0).

### Auth de Codex ✅ DOCUMENTADO
**Antes**: `codex-cli 0.180.0` instalado pero sin autenticar (`codex doctor` ✗). Bloquea a usuarios de Codex.

**Solución**: Documentado en `docs/codex-auth.md`. El usuario debe autenticarse con `codex auth login` o configurar `OPENAI_API_KEY`.

### Decisión MCP abierta ✅ FORMALIZADA
**Antes**: ¿MCP de Postgres (solo lectura) o mantener `bd.mjs`? La recomendación fue `bd.mjs`, pero no está formalizada en ningún doc.

**Solución**: Decisión formalizada en `docs/decision-mcp.md`. Se mantiene `bd.mjs` por seguridad, simplicidad, control y portabilidad.