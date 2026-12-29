---
name: "flujo-analista"
description: "Usa cuando el usuario escriba @flujo-analista para coordinar el equipo de análisis y calidad."
metadata:
  hermes:
    tags: [flujo, analista, calidad]
---

# @flujo-analista

Flujo de análisis y calidad. Orquesta el equipo de análisis y QA en paralelo a @manager y @flujo-hu.

## Flujo

### Fase 1 — Análisis
1. Líder de análisis y PO presenta requerimiento completo (prototipo, no mockup).
2. PO aprueba → inicia ciclo de análisis.
3. Analista responsable delega tareas a agentes:
   - @preanalisis elabora documento de preanálisis.
   - @rfp realiza RFP.
   - @diseno realiza diseño.
   - @diagrama realiza diagramas de flujo.
   - @dbml base de datos en DBML.
4. Líder de análisis aprueba → retroalimentación o aprobación.
5. PO aprueba → pasa a QA.

### Fase 2 — Calidad (QA)
1. Líder QA y PO define estrategia de QA.
2. Analista QA delega tareas a agentes:
   - @qa-plan elabora planes de pruebas.
   - @qa-auto genera scripts de automatización.
3. Líder QA aprueba → pasa a desarrollo.

### Fase 3 — Desarrollo
1. Desarrollador implementa según diseño y contratos aprobados.
2. Usa @flujo-hu para el flujo fase por fase (HU → código).
3. Usa @auditor para cierre de calidad.

## Agentes coordinados

- @preanalisis
- @rfp
- @diseno
- @diagrama
- @dbml
- @qa-plan
- @qa-auto

## Referencias

- Diagrama: `docs/diagramas/Flujo analisis IA V2.drawio`
- Propuesta: `docs/propuesta-equipo-analisis-calidad.md`
