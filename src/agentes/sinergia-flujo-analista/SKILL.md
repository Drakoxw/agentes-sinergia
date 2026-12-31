---
name: "sinergia-flujo-analista"
description: "Usa cuando el usuario escriba @sinergia-flujo-analista para coordinar el equipo de análisis y calidad."
metadata:
  hermes:
    tags: [flujo, analista, calidad]
---

# @sinergia-flujo-analista

> **Modo de ejecución (flujo interactivo):** este agente coordina con aprobaciones 🔒 y mantiene el flujo entre agente y usuario. Su forma primaria es la **skill** (`/skill:sinergia-flujo-analista` o escribir `@sinergia-flujo-analista`): cada fase de decisión se consulta al usuario y espera respuesta. El **subagente** (`@` menú) solo sirve para trabajo autónomo/cerrado; si necesita una aprobación, se detiene y la devuelve en el informe (no conversa).

Flujo de análisis y calidad. Orquesta el equipo de análisis y QA en paralelo a @sinergia-manager y @sinergia-flujo.

## Flujo

### Fase 1 — Análisis
1. Líder de análisis y PO presenta requerimiento completo (prototipo, no mockup).
2. PO aprueba → inicia ciclo de análisis.
3. Analista responsable delega tareas a agentes:
   - @sinergia-preanalisis elabora documento de preanálisis.
   - @sinergia-rfp realiza RFP.
   - @sinergia-diseno realiza diseño.
   - @sinergia-diagrama realiza diagramas de flujo.
   - @sinergia-dbml base de datos en DBML.
4. Líder de análisis aprueba → retroalimentación o aprobación.
5. PO aprueba → pasa a QA.

### Fase 2 — Calidad (QA)
1. Líder QA y PO define estrategia de QA.
2. Analista QA delega tareas a agentes:
   - @sinergia-qa-plan elabora planes de pruebas.
   - @sinergia-qa-auto genera scripts de automatización.
3. Líder QA aprueba → pasa a desarrollo.

### Fase 3 — Desarrollo
1. Desarrollador implementa según diseño y contratos aprobados.
2. Usa @sinergia-flujo para el flujo fase por fase (HU → código).
3. Usa @sinergia-auditor para cierre de calidad.

## Agentes coordinados

- @sinergia-preanalisis
- @sinergia-rfp
- @sinergia-diseno
- @sinergia-diagrama
- @sinergia-dbml
- @sinergia-qa-plan
- @sinergia-qa-auto

## Referencias

- Diagrama: `docs/diagramas/Flujo analisis IA V2.drawio`
- Propuesta: `docs/propuesta-equipo-analisis-calidad.md`
