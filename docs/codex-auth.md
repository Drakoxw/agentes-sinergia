# Auth de Codex — Bloqueante

## Estado actual

`codex-cli 0.180.0` está instalado pero **sin autenticar**. `codex doctor` muestra ✗ auth.

## Impacto

Los usuarios de Codex no pueden usar las skills instaladas hasta que se autentiquen.

## Solución

El usuario debe autenticarse con Codex:

```bash
codex auth login
```

O configurar una API key de OpenAI en las variables de entorno:

```bash
export OPENAI_API_KEY=tu-api-key
```

## Referencias

- `codex doctor`: verifica el estado de autenticación
- `codex auth login`: inicia sesión
- Documentación de Codex: https://github.com/openai/codex
