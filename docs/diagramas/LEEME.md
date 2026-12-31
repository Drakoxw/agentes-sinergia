# Diagramas de flujos de trabajo

Este directorio contiene los diagramas y el generador para los flujos de trabajo del SDK:

- **@sinergia-manager**: orquestrador por épica (8 pasos: 3 pre-steps + 5 fases).
- **@sinergia-flujo**: flujo fase por fase sobre una HU (13 pasos: 4 pre-steps + 9 etapas).
- **Flujo analisis IA V2**: integración de IA al equipo de análisis y calidad (7 swimlanes: Líder de análisis y PO, Analista responsable, IA · Agentes, HUMANO · Líder QA y PO, HUMANO · Analista QA, IA · Agentes QA, HUMANO · Desarrollo).

## Archivos

### Generados automáticamente
- `Diagrama_Manager.drawio.html` — diagrama del flujo @sinergia-manager
- `Diagrama_Flujo_HU.drawio.html` — diagrama del flujo @sinergia-flujo

### Diagramas existentes
- `Flujo analisis IA V2.drawio` — diagrama del flujo de integración IA al equipo de análisis y calidad (72KB, 3 páginas, 107 vertices, 68 edges)

### Herramientas
- `generar_diagramas.py` — generador de diagramas (lee SKILL.md y produce drawio HTML)

## Cómo regenerar los diagramas

```bash
python docs/diagramas/generar_diagramas.py
# o
npm run diagramas
```

El generador lee `src/agentes/sinergia-manager/SKILL.md` y `src/agentes/sinergia-flujo/SKILL.md`, extrae las fases/etapas y produce los diagramas en `docs/diagramas/`.

## Sincronización automática

El workflow de CI (`.github/workflows/ci.yml`) incluye un job `diagramas` que:

1. Ejecuta el generador.
2. Verifica que los diagramas generados coincidan con los commiteados.
3. Si un developer modificó un SKILL.md sin regenerar los diagramas, el job falla.

**Regla**: cada vez que modifiques `src/agentes/sinergia-manager/SKILL.md` o `src/agentes/sinergia-flujo/SKILL.md`, ejecuta `npm run diagramas` y commitea los diagramas regenerados.

## Estilo

Los diagramas generados siguen el estilo de `Diagrama_Synappta_Inmoviliaria.drawio.html` (referencia externa):

- Nodos: `fillColor=#09555B`, `strokeColor=light-dark(#BAC8D3,#FF0080)`, `fontColor=#EEEEEE`.
- Nodos de aprobación (🔒): `fillColor=#8B0000`.
- Edges: `strokeColor=#0B4D6A`, `edgeStyle=orthogonalEdgeStyle`.
- Formato HTML embed con `data-mxgraph` y viewer de diagrams.net.

## Propuesta: Equipo de Análisis y Calidad

Ver `docs/propuesta-equipo-analisis-calidad.md` para la propuesta de integración del equipo de análisis y calidad al SDK.