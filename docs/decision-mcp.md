# Decisión: MCP de Postgres vs bd.mjs

## Decisión formalizada

**Se mantiene `bd.mjs` como herramienta de consulta SQL de solo lectura.**

## Razones

1. **Seguridad**: `bd.mjs` valida que las consultas sean de solo lectura y rechaza mutaciones (exit 6). MCP de Postgres podría permitir mutaciones si no se configura correctamente.

2. **Simplicidad**: `bd.mjs` ya está implementado, probado (8 golden evals) y documentado. Agregar MCP requeriría configuración adicional y validación de esquemas.

3. **Control**: `bd.mjs` centraliza la conexión en `.env` y valida que no se conecte a producción. MCP requeriría configuración similar pero con más superficie de ataque.

4. **Portabilidad**: `bd.mjs` funciona con `psql` o `pg` (Node.js). MCP requeriría un servidor MCP separado.

## Alternativa considerada

MCP de Postgres (solo lectura) podría ser una alternativa si se necesita integración con herramientas MCP. Sin embargo, la recomendación es mantener `bd.mjs` por las razones anteriores.

## Referencias

- `redmine/bd.mjs`: herramienta de consulta SQL de solo lectura
- `evals/eval.py`: 8 golden evals que validan bd.mjs
- `contratos/codigos.json`: códigos de salida (0-6)
