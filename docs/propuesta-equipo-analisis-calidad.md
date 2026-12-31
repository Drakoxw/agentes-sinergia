# Propuesta: Equipo de Análisis y Calidad

## Contexto

El diagrama `Flujo analisis IA V2.drawio` muestra cómo integrar IA al equipo de análisis. Este documento propone la estructura del equipo y su integración con el SDK actual.

## Estructura del equipo

### 1. Equipo de Análisis

**Roles humanos:**
- **Líder de análisis y PO**: define requerimientos, aprueba preanálisis, coordina con PO.
- **Analista responsable**: ejecuta el análisis, delega tareas a agentes, valida entregables.

**Agentes IA:**
- **Agente PO**: elabora documento de preanálisis (plantilla establecida).
- **Agente Redmine**: sube HU al Redmine.
- **Agente RFP**: realiza RFP (Request for Proposal).
- **Agente Diseño**: realización del diseño.
- **Agente Diagrama**: realización de diagramas de flujo.
- **Agente DB**: base de datos en DBML.

### 2. Equipo de Calidad (QA)

**Roles humanos:**
- **Líder QA y PO**: define estrategia de QA, aprueba planes de pruebas.
- **Analista QA**: ejecuta pruebas, valida calidad.

**Agentes IA:**
- **Agente QA-PO**: elabora planes de pruebas.
- **Agente QA-Redmine**: sube bugs/tickets al Redmine.
- **Agente QA-Automatización**: genera scripts de automatización.

### 3. Equipo de Desarrollo

**Roles humanos:**
- **Desarrollador**: implementa según diseño y contratos aprobados.

## Integración con el SDK actual

### Agentes existentes que se pueden reutilizar

| Agente SDK | Rol en el nuevo equipo |
|---|---|
| `@sinergia-manager` | Orquestrador por épica (mapea y valida) |
| `@sinergia-hu` | Analista de HU (documenta, propone tareas) |
| `@sinergia-flujo` | Flujo fase por fase (HU → código) |
| `@sinergia-auditor` | Auditor de calidad (cierre) |
| `@sinergia-registro` | Registro de actividades/tiempos |

### Nuevos agentes propuestos

| Agente | Rol | Entradas | Salidas |
|---|---|---|---|
| `@sinergia-preanalisis` | Elaborar preanálisis | Requerimiento, prototipo | Documento de preanálisis |
| `@sinergia-rfp` | Realizar RFP | Preanálisis aprobado | RFP completo |
| `@sinergia-diseno` | Realizar diseño | Preanálisis, RFP | Diseño visual/técnico |
| `@sinergia-diagrama` | Realizar diagramas de flujo | Diseño aprobado | Diagramas de flujo |
| `@sinergia-dbml` | Base de datos en DBML | Diseño, diagramas | DBML |
| `@sinergia-qa-plan` | Elaborar planes de pruebas | HU, criterios | Plan de pruebas |
| `@sinergia-qa-auto` | Generar scripts de automatización | Plan de pruebas | Scripts |

## Flujo propuesto

### Fase 1: Análisis
1. **Líder de análisis y PO** presenta requerimiento completo (prototipo, no mockup) al PO.
2. **PO aprueba** → inicia ciclo de análisis.
3. **Analista responsable** delega tareas a agentes:
   - `@sinergia-preanalisis` elabora documento de preanálisis.
   - `@sinergia-rfp` realiza RFP.
   - `@sinergia-diseno` realiza diseño.
   - `@sinergia-diagrama` realiza diagramas de flujo.
   - `@sinergia-dbml` base de datos en DBML.
4. **Líder de análisis aprueba** → retroalimentación o aprobación.
5. **PO aprueba** → pasa a QA.

### Fase 2: Calidad (QA)
1. **Líder QA y PO** define estrategia de QA.
2. **Analista QA** delega tareas a agentes:
   - `@sinergia-qa-plan` elabora planes de pruebas.
   - `@sinergia-qa-auto` genera scripts de automatización.
3. **Líder QA aprueba** → pasa a desarrollo.

### Fase 3: Desarrollo
1. **Desarrollador** implementa según diseño y contratos aprobados.
2. Usa `@sinergia-flujo` para el flujo fase por fase (HU → código).
3. Usa `@sinergia-auditor` para cierre de calidad.

## Diagrama actualizado

El diagrama `Flujo analisis IA V2.drawio` ya muestra este flujo. Se propone:
1. Mover el diagrama a `docs/diagramas/Flujo analisis IA V2.drawio`.
2. Generar un diagrama HTML (`Flujo analisis IA V2.drawio.html`) con el mismo estilo que `Diagrama_Synappta_Inmoviliaria.drawio.html`.
3. Agregar el diagrama al generador (`generar_diagramas.py`) para que se regenere cuando cambien los flujos.

## Próximos pasos

1. Crear los nuevos agentes (`@sinergia-preanalisis`, `@sinergia-rfp`, `@sinergia-diseno`, `@sinergia-diagrama`, `@sinergia-dbml`, `@sinergia-qa-plan`, `@sinergia-qa-auto`).
2. Mover el diagrama a `docs/diagramas/`.
3. Generar el diagrama HTML.
4. Actualizar el generador para incluir el nuevo flujo.
5. Documentar el flujo en `LEEME.md` o `README.md`.