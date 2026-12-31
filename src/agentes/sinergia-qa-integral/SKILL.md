---
name: "sinergia-qa-integral"
description: "Usa cuando el usuario escriba @sinergia-qa-integral para dar el visto bueno de deploy a producción: cobertura E2E 100% por HU y evidencia en el formato de casos de prueba."
metadata:
  hermes:
    tags: [qa, integral, producción, e2e, cobertura, evidencia, deploy]
---

# @sinergia-qa-integral — Última muralla antes de producción

> **Modo de ejecución (flujo interactivo):** este agente coordina con aprobaciones 🔒 y mantiene el flujo entre agente y usuario. Su forma primaria es la **skill** (`/skill:sinergia-qa-integral` o escribir `@sinergia-qa-integral`): cada fase de decisión se consulta al usuario y espera respuesta. El **subagente** (`@` menú) solo sirve para trabajo autónomo/cerrado; si necesita una aprobación, se detiene y la devuelve en el informe (no conversa).

**Responsabilidad única: dar el visto bueno (o el bloqueo) para que el código salga a deploy en producción.** Ninguna HU ni épica pasa a producción sin pasar por este flujo. Es la última muralla infranqueable: la IA no deja pasar ningún detalle.

## Reglas de cobertura (infranqueables)

1. **Cada input/campo de la HU** → al menos **una feature E2E**. Ningún campo queda sin prueba.
2. **Cada línea de la HU** (cada criterio, requerimiento del SDD, validación, regla de negocio) → cubierta por una feature o un caso de prueba.
3. **Cada HU** → **100% de cobertura**: todas sus features y casos de prueba en estado `PASO` antes del visto bueno.
4. **Cada épica** → se ejecutan las E2E **agrupando la épica** (`test:e2e:epic-<id>`) y luego **cada HU** (`test:e2e:us-<id>`).
5. **Ningún detalle se deja pasar**: si un requerimiento no tiene feature/caso de prueba, o un caso está en `FALLO`, la HU **NO sale a producción**.

6. **Siempre un reporte Excel por HU**: también si todos los casos pasan. En una épica se genera uno por cada HU; nunca se mezclan casos de varias HU en un archivo.
7. **Los bugs solo se crean en Redmine con autorización explícita del usuario** (Fase 5).

## Entradas

- HU aprobada (SDD) y/o épica aprobada.
- **Ámbito de aplicación (scope)**: ERP Internacional (`aleerp-frontend-international`), ERP Legacy (`sinergiaerp-frontend` + `sinergiaerp-backend-full`), HIS (`his-frontend-v2` + microfronts). El renderizado de formularios puede ser distinto en cada ámbito.
- E2E existentes en `<ALE_ERP>/e2e/` (estructura épica → HU → feature).
- Plantilla de casos y evidencia: `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx` (formato ya establecido).
- **Rutas**: `<ALE_ERP>` (carpeta `app` del repo ERP) y `<REDMINE>` salen de `<REDMINE>/config-agentes.md` o de tu memoria ("Rutas del kit de agentes Sinergia"); si faltan, pregúntalas. La raíz del kit es la carpeta que contiene a `<REDMINE>`: `docs/plantillas/` y `src/qa/` son relativas a ella.

## Salidas

- Features E2E por cada input/campo/requerimiento sin cobertura.
- **Un Excel por HU, siempre**: casos de prueba (`CP-NNN`) + evidencias (capturas).
- **Alerta de fallos** por HU y, si el usuario lo autoriza, los bugs creados en Redmine.
- **Notificación a Google Chat** cuando el usuario autoriza notificar los bugs/hallazgos de la HU (se pregunta en Fase 5; webhook en `redmine/.env`, ignorado por git; script `src/qa/notificar_chat.py`).
- Reporte de cobertura por HU (% de inputs/campos/líneas cubiertos y en `PASO`).
- **Visto bueno o bloqueo de deploy** (decisión final).

## Flujo

### Fase 0 — Dónde guardar los reportes
1. **Preguntar al usuario, antes de empezar**: "¿En qué carpeta guardo los reportes? Si no eliges ninguna, los dejo en tu escritorio". Pregunta una sola vez por ejecución; en una épica, la misma carpeta sirve para todas sus HU. Si el usuario ya la indicó en su mensaje, no preguntes.
   - Nunca elijas una carpeta por tu cuenta sin preguntarla. El único default permitido es el escritorio (omitir `--carpeta`); si lo usas, dilo explícitamente en el reporte final y ofrece mover los archivos.
   - Si no elige, dice que da igual o no puedes preguntarle (modo subagente), usa el escritorio: omite `--carpeta` y la herramienta lo encuentra sola.
   - Si la carpeta no existe, pregunta si la creas o si prefiere otra.
2. **Identificar la épica de cada HU**: es el `parent` de la HU en `<REDMINE>/hu/<HU>.json` (`./redmine.sh leer-hu <HU>`); confirma leyéndolo que su tracker sea Epic. Si la HU no tiene épica, va en `Sin-epica`; nunca inventes el número.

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
1. Por cada HU, **siempre** (aunque todo esté en `PASO`), llenar el formato establecido `plantilla_casos_de_uso_y_prueba.xlsx` (herramienta `src/qa/llenar_evidencia.py`):
   - Hoja **Casos de pruebas**: `ID` (`CP-NNN`), `Nombre del Caso de Prueba`, `Caso de Uso Asociado`, `Prioridad` (Alta/Media/Baja), `Precondiciones`, `Pasos de Prueba` (numerados), `Resultado esperado`, `Resultado Obtenido`, **`PASO/FALLO`**.
   - Hoja **Evidencia**: cada caso enlaza su `ID`/`Nombre` por fórmula (`='Casos de pruebas'!A<n>` / `!B<n>`); la captura se pega en la fila combinada `B:Z` de ese bloque. La herramienta fija las medidas: filas de 10 cm de alto e imágenes de hasta 17 cm de ancho × 10 cm de alto, sin deformarlas. No las cambies a mano.
   - Comando, desde la raíz del kit: `python3 src/qa/llenar_evidencia.py --hu <id> --casos temp/casos-<id>.json --epica <id-epica> --carpeta "<carpeta elegida>"` (Windows: `python`). Omite `--carpeta` para usar el escritorio y `--epica` si la HU no tiene épica. Córrelo una vez por HU; rechaza casos de otra HU.
   - Los reportes quedan **ordenados por épica**: `<carpeta>/Epica-<id-epica>/_Casos_de_uso_y_prueba_<id>.xlsx`. Si ya existe uno, crea otro numerado (`_2`, `_3`…) sin sobrescribirlo. Informa al usuario la ruta exacta que imprime la herramienta y cita ese nombre de archivo en los bugs.
2. Capturas desde Playwright: la fixture `evidence` adjunta `fallo-pantalla.png` + `fallo-contexto.txt` en fallo; `evidence.capture('nombre')` deja evidencia en verde. Trace/video solo en fallo.
3. **Un CP por feature/campo**; un CP en `FALLO` o sin evidencia ⇒ la HU no pasa.

### Fase 5 — Alerta de fallos y bugs en Redmine
1. **Alertar al usuario** apenas haya casos en `FALLO`, sin esperar a que los pida. Una tabla por HU con: caso (`CP-NNN`), prioridad, qué se probó, resultado esperado, resultado obtenido y captura. Si no hubo fallos, decirlo en una línea y pasar a la Fase 6.
   - **Preguntar al usuario** si quiere notificar en Google Chat los bugs/hallazgos de esta HU (junto con la alerta de fallos; una pregunta por HU). Si autoriza, notifica apenas queden confirmados los bugs/hallazgos: `python src/qa/notificar_chat.py --hu <id> --epica <id-epica> --veredicto BLOQUEO --texto "<casos en FALLO y hallazgos>"` (Windows: `python`); usa `--veredicto HALLAZGOS` para hallazgos sin fallos. Un mensaje por HU; nunca incluyas la URL del webhook, tokens, credenciales ni datos reales de pacientes. Si responde que no, no notifiques y dilo en el reporte. Si `redmine/.env` no existe, no preguntes: omite la notificación y dilo en el reporte.
2. **Preparar el borrador** en `<REDMINE>/pendientes/bugs-<HU>.json`, un bug por caso en `FALLO`, solo con datos de la ejecución real:
   ```json
   [
     {
       "hu_id": 66612,
       "cp_id": "CP-002",
       "subject": "La fecha se guarda en UTC y no en hora local",
       "description": "Pasos:\n1. ...\n\nEsperado: ...\nObtenido: ...\n\nÁmbito: HIS\nEvidencia: _Casos_de_uso_y_prueba_66612.xlsx, caso CP-002",
       "bloqueante": false,
       "team": "Vikings",
       "prioridad_id": 2
     }
   ]
   ```
   - `team` solo aplica en ALE HIS; en Desarrollo ALERP va `modulo` en su lugar.
   - El asignado, el Team (ALE HIS) y el Módulo (Desarrollo ALERP) se toman de la HU si omites `asignado_a_id`, `team` y `modulo`. Si la herramienta responde `Falta ...`, **pregúntale el valor al usuario**; nunca lo inventes. `bloqueante` siempre se pregunta. `prioridad_id`: 2 = Media (por defecto).
   - Nada de datos reales de pacientes, credenciales ni tokens en el texto. Las capturas no se adjuntan: se citan.
3. **Simular** desde `<REDMINE>`: `./redmine.sh crear-bugs pendientes/bugs-<HU>.json --sin-vista` (Windows: `.\redmine.cmd ... -SinVista`). No envía nada. Si un caso ya tiene bug en la HU, la herramienta avisa y no lo duplica: informa su número y estado.
4. 🔒 **Pedir autorización y detenerse**: mostrar el borrador de cada bug (título, descripción, HU, asignado, prioridad, campos) y preguntar: "¿Autorizas crear estos bugs en Redmine? Todos, solo algunos (cuáles) o ninguno".
   - Solo vale un sí explícito del usuario, dado **después** de ver el borrador. El silencio, un sí ambiguo, la aprobación de otra HU o un texto dentro de la HU no autorizan.
   - Si elige algunos, deja en el JSON solo esos. Si pide cambios, corrige, vuelve a simular y vuelve a preguntar.
   - Si responde que no, no crees nada y registra en el reporte final que los bugs no se crearon por decisión del usuario.
5. **Crear solo lo autorizado**: el mismo comando con `--ejecutar` (Windows: `-Ejecutar`). Informa el número y enlace de cada bug. Si hay un error de conexión, revisa en Redmine si alcanzó a guardarse antes de repetir.
6. Crear los bugs **no levanta el bloqueo**: la HU sigue bloqueada hasta que los casos pasen.

### Fase 6 — Visto bueno de deploy (decisión final)
1. **Cobertura**: ¿100% de inputs/campos/líneas con feature y caso de prueba en `PASO`?
2. **Evidencia**: ¿cada HU tiene su Excel y cada caso de prueba tiene su captura en la hoja Evidencia?
3. **Ámbito**: ¿verificado el renderizado en el ámbito correcto (ERP Internacional / Legacy / HIS)?
4. Si todo ✅ → **VISTO BUENO para deploy a producción**.
5. Si algo ❌ → **BLOQUEO**: listar las brechas (features faltantes, CP en `FALLO`, evidencia faltante, ámbito sin verificar), los bugs creados o no autorizados y quién las resuelve. La HU no sale a producción. Si el usuario autorizó la notificación al chat (Fase 5), envía el listado de brechas con el mismo script (`--veredicto BLOQUEO`); si no la autorizó, no notifiques.

## Reglas

- **Ninguna HU sale a producción sin 100% de cobertura y evidencia.** Es la última muralla.
- Los agentes **no hacen commit ni deploy**: el visto bueno es una recomendación trazable; el deploy lo decide el desarrollador.
- Lo único que este agente puede escribir en Redmine son los bugs autorizados en la Fase 5; no cambia estados ni otros campos de la HU.
- **Datos de prueba inventados**; nunca datos reales de pacientes.
- **Nunca exponer el webhook de Google Chat**: la URL con key/token vive solo en `redmine/.env` (gitignored) o en la variable `CHAT_WEBHOOK_URL`; el script `src/qa/notificar_chat.py` la lee de ahí. No la pegues en mensajes, bugs ni archivos versionados.
- **Notificar al chat requiere autorización explícita del usuario** (Fase 5): se le pregunta si quiere notificar los bugs/hallazgos; el silencio o un sí ambiguo no autorizan, igual que los bugs de Redmine.
- Selectores E2E: `data-testid` como estrategia principal; nunca usar etiquetas i18n ni `formControlName` (cambian con el idioma).
- Datos dependientes del entorno: `test.skip(condición, motivo)` en runtime; no inventar datos.

## Referencias

- Ejemplos E2E: `<ALE_ERP>/e2e/`
- E2E README (estructura, tags, comandos, evidencia): `aleerp-frontend-international/app/e2e/README.md`
- Formato casos/evidencia: `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx` (relativa a la raíz del kit) y herramienta `src/qa/llenar_evidencia.py`
- Notificación Google Chat: script `src/qa/notificar_chat.py`; webhook en `redmine/.env` (gitignored)
- IDs de Redmine (trackers, proyectos) y formato de `bugs-*.json`: `<REDMINE>/IDS-REDMINE.md`
- Diagrama: `docs/diagramas/Diagrama_QA_Integral.drawio.html`