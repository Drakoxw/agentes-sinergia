---
name: "qa-integral"
description: "Usa cuando el usuario escriba @qa-integral para dar el visto bueno de deploy a producción: cobertura E2E 100% por HU y evidencia en el formato de casos de prueba."
metadata:
  hermes:
    tags: [qa, integral, producción, e2e, cobertura, evidencia, deploy]
---

# @qa-integral — Última muralla antes de producción

**Responsabilidad única: dar el visto bueno (o el bloqueo) para que el código salga a deploy en producción.** Ninguna HU ni épica pasa a producción sin pasar por este flujo. Es la última muralla infranqueable: la IA no deja pasar ningún detalle.

## Reglas de cobertura (infranqueables)

1. **Cada input/campo de la HU** → al menos **una feature E2E**. Ningún campo queda sin prueba.
2. **Cada línea de la HU** (cada criterio, requerimiento del SDD, validación, regla de negocio) → cubierta por una feature o un caso de prueba.
3. **Cada HU** → **100% de cobertura**: todas sus features y casos de prueba en estado `PASO` antes del visto bueno.
4. **Cada épica** → se ejecutan las E2E **agrupando la épica** (`test:e2e:epic-<id>`) y luego **cada HU** (`test:e2e:us-<id>`).
5. **Ningún detalle se deja pasar**: si un requerimiento no tiene feature/caso de prueba, o un caso está en `FALLO`, la HU **NO sale a producción**.

## Entradas

- HU aprobada (SDD) y/o épica aprobada.
- **Ámbito de aplicación (scope)**: ERP Internacional (`aleerp-frontend-international`), ERP Legacy (`sinergiaerp-frontend` + `sinergiaerp-backend-full`), HIS (`his-frontend-v2` + microfronts). El renderizado de formularios puede ser distinto en cada ámbito.
- E2E existentes en `<ALE_ERP>/e2e/` (estructura épica → HU → feature).
- Plantilla de casos y evidencia: `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx` (formato ya establecido).
- **Rutas**: `<ALE_ERP>` (carpeta `app` del repo ERP) y `<REDMINE>` salen de `<REDMINE>/config-agentes.md` o de tu memoria ("Rutas del kit de agentes Sinergia"); si faltan, pregúntalas. La raíz del kit es la carpeta que contiene a `<REDMINE>`: `docs/plantillas/` y `src/qa/` son relativas a ella.

## Salidas

- Features E2E por cada input/campo/requerimiento sin cobertura.
- Casos de prueba (`CP-NNN`) + evidencias (capturas) por HU en el formato Excel.
- Reporte de cobertura por HU (% de inputs/campos/líneas cubiertos y en `PASO`).
- **Visto bueno o bloqueo de deploy** (decisión final).

## Flujo

### Fase 1 — Análisis de cobertura (SDD + HU)
1. Leer la HU/SDD completa: extraer **cada línea**, criterio, input/campo, validación y regla de negocio. Nada se omite.
2. Identificar el **ámbito de aplicación**: el renderizado de formularios puede ser distinto en cada ámbito (ERP Internacional / Legacy / HIS); adaptar el análisis al ámbito correcto.
3. Cruzar cada requerimiento con las features E2E existentes (`us.ts` → `features[]`) y los specs en `features/`.
4. Marcar cada requerimiento **sin feature** como **brecha de cobertura** (bloquea el deploy). Listarlas.

### Fase 2 — Generación de features E2E
1. Por cada input/campo/requerimiento sin cobertura, crear una feature:
   - Entrada en `features` de `us.ts` (`id`, `title`, `criteria`, `spec`).
   - Spec en `features/NN-<id>.spec.ts` con tags acumulativos (`@epic-<id>`, `@us-<id>`, `@feature-<id>`).
   - Page object `<pantalla>.page.ts` y `data-testid` en el template si falta un selector estable.
2. Estructura por HU: `epics/<épica>/US-<id>-<codigo>/` con `us.ts`, `fixtures.ts`, `<pantalla>.page.ts` y `features/`.
3. Un spec por feature; un `describe` por feature con el código de la HU en el título; los tests no dependen del orden.

### Fase 3 — Ejecución E2E agrupada
1. **Épica completa**: `npm run test:e2e:epic-<id>` (o `npx playwright test --grep @epic-<id>`).
2. **Por HU**: `npm run test:e2e:us-<id>` (script por HU en `package.json`: `playwright test --grep @us-<id>`).
3. **Evidencia completa**: `npm run test:e2e:evidence` o `E2E_SCREENSHOTS=always npx playwright test --grep @us-<id>` (captura pantalla y video de cada test).

### Fase 4 — Casos de prueba y evidencia (Excel)
1. Por cada HU, llenar el formato establecido `plantilla_casos_de_uso_y_prueba.xlsx` (herramienta `src/qa/llenar_evidencia.py`):
   - Hoja **Casos de pruebas**: `ID` (`CP-NNN`), `Nombre del Caso de Prueba`, `Caso de Uso Asociado`, `Prioridad` (Alta/Media/Baja), `Precondiciones`, `Pasos de Prueba` (numerados), `Resultado esperado`, `Resultado Obtenido`, **`PASO/FALLO`**.
   - Hoja **Evidencia**: cada caso enlaza su `ID`/`Nombre` por fórmula (`='Casos de pruebas'!A<n>` / `!B<n>`); la captura se pega en la fila combinada `B:Z` de ese bloque.
2. Capturas desde Playwright: la fixture `evidence` adjunta `fallo-pantalla.png` + `fallo-contexto.txt` en fallo; `evidence.capture('nombre')` deja evidencia en verde. Trace/video solo en fallo.
3. **Un CP por feature/campo**; un CP en `FALLO` o sin evidencia ⇒ la HU no pasa.

### Fase 5 — Visto bueno de deploy (decisión final)
1. **Cobertura**: ¿100% de inputs/campos/líneas con feature y caso de prueba en `PASO`?
2. **Evidencia**: ¿cada caso de prueba tiene su captura en la hoja Evidencia?
3. **Ámbito**: ¿verificado el renderizado en el ámbito correcto (ERP Internacional / Legacy / HIS)?
4. Si todo ✅ → **VISTO BUENO para deploy a producción**.
5. Si algo ❌ → **BLOQUEO**: listar las brechas (features faltantes, CP en `FALLO`, evidencia faltante, ámbito sin verificar) y quién las resuelve. La HU no sale a producción.

## Reglas

- **Ninguna HU sale a producción sin 100% de cobertura y evidencia.** Es la última muralla.
- Los agentes **no hacen commit ni deploy**: el visto bueno es una recomendación trazable; el deploy lo decide el desarrollador.
- **Datos de prueba inventados**; nunca datos reales de pacientes.
- Selectores E2E: `data-testid` como estrategia principal; nunca usar etiquetas i18n ni `formControlName` (cambian con el idioma).
- Datos dependientes del entorno: `test.skip(condición, motivo)` en runtime; no inventar datos.

## Referencias

- Ejemplos E2E: `<ALE_ERP>/e2e/`
- E2E README (estructura, tags, comandos, evidencia): `aleerp-frontend-international/app/e2e/README.md`
- Formato casos/evidencia: `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx` (relativa a la raíz del kit) y herramienta `src/qa/llenar_evidencia.py`
- Diagrama: `docs/diagramas/Diagrama_QA_Integral.drawio.html`