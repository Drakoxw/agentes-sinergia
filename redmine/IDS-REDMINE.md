# IDs de Redmine (redmine.aleerp.com)

Descubiertos con la API el 13-nov-2026. Los agentes usan esta tabla para armar los JSON de `pendientes/`.

## Usuario y proyectos
| Qué | ID |
|---|---|
| Tu usuario | se detecta solo: `./redmine.sh yo` |
| Proyecto ALE HIS | 117 |
| Proyecto Desarrollo ALERP | 97 |
| Proyecto Tiquetera 2.0 | 124 |
| Proyecto SIHOS WEB | 98 |
| Proyecto TH-Talento humano | 80 |

Ojo: las HU de facturación (Fee guides, reportes, Providers) están en **ALE HIS (117)** aunque el código esté en el repo de ERP.

## Trackers (ALE HIS)
| Tracker | ID |
|---|---|
| Tarea | 21 |
| Historia de Usuario | 38 |
| Epic | 19 |
| Bugs | 27 |
| Mejoras | 41 |

## Estados del tablero Agile
| Estado | ID |
|---|---|
| PRODUCT BACKLOG | 1 |
| BACKLOG | 41 |
| SPRINT BACKLOG | 40 |
| ANALYSIS & DESING | 47 |
| IN PROCESS | 42 |
| TESTING | 45 |
| DEPLOY | 46 |
| LOCKED | 44 |
| DONE (cerrado) | 43 |

## Actividades de tiempo
| Actividad | ID |
|---|---|
| Desarrollo | 9 |
| Análisis | 21 |
| Diseño | 8 |
| Pruebas | 15 |
| Reunión | 23 |
| Soporte | 19 |
| Implementación | 12 |
| Investigación | 24 |
| Capacitación | 22 |
| Evento | 27 |
| Desplazamiento | 26 |
| Ausentismo | 25 |

## Sprints Agile (ALE HIS)
| Sprint | ID | Inicio | Fin |
|---|---|---|---|
| HIS - Sprint 055 | 113 | 2026-09-22 | 2026-10-05 |
| HIS - Sprint 056 | 114 | 2026-10-26 | 2026-11-10 |
| HIS - Sprint 057 | 115 | 2026-11-11 | 2026-11-25 |
| HIS - Sprint 058 - Terminar | 116 | 2026-11-10 | 2026-11-23 |

Para actualizar esta lista: `./redmine.sh sprints`. En Windows usa `.\redmine.cmd` en lugar de `./redmine.sh`, y `-Ejecutar` en lugar de `--ejecutar`.

## Tareas fijas
| Tarea | ID |
|---|---|
| Reuniones y actividades, <tu nombre> — sprint <N> (actual) | <N° de tu tarea> |

Al empezar un sprint nuevo, agrega aquí la tarea de reuniones de ese sprint.

## Formato de `pendientes/tareas-*.json`
```json
[
  {
    "clave": "78432-1",
    "parent_issue_id": 78432,
    "subject": "Frontend - Providers Billing Nuevo/Editar",
    "description": "Alcance y link al doc: docs/epics/.../US-78432-....md",
    "start_date": "2026-11-13",
    "due_date": "2026-11-18",
    "estimated_hours": 16,
    "sprint_id": 115,
    "story_points": null
  }
]
```
`proyecto_id` es opcional (se toma el del padre). `status_id` es opcional (Redmine pone el de defecto).

## Formato de `pendientes/bugs-*.json`
Lo arma `@qa-integral`; solo se envía con autorización del usuario (`./redmine.sh crear-bugs <archivo>`; simula sin `--ejecutar`).
```json
[
  {
    "hu_id": 66612,
    "cp_id": "CP-002",
    "subject": "La fecha se guarda en UTC y no en hora local",
    "description": "Pasos, esperado, obtenido y evidencia",
    "bloqueante": false,
    "team": "Vikings",
    "prioridad_id": 2
  }
]
```
- El bug queda como hijo de la HU, con el título `[CP-002] ...`. Si la HU ya tiene un bug de ese caso, no se duplica.
- Campos personalizados: `bloqueante` (58), `team` (66, obligatorio en ALE HIS) y `modulo` (7, obligatorio en Desarrollo ALERP).
- `asignado_a_id`, `team` y `modulo` son opcionales si la HU los tiene. Lo que falte sale como error: hay que preguntarlo.

## Formato de `pendientes/tiempos-*.json`
Cada fila lleva **`issue_id`** (N° de tarea) **o** **`hu_id`** (N° de HU).
Con `hu_id`, el script busca la tarea hija de la HU; si no tiene, la **crea** (nombre `tarea_subject`, o "FRONTEND" por defecto) y le registra el tiempo.

```json
[
  { "issue_id": 78496, "spent_on": "2026-11-13", "hours": 2.5, "activity_id": 9, "comments": "Se crea el formulario de Billing" },
  { "hu_id": 78433, "tarea_subject": "FRONTEND", "sprint_id": 115, "spent_on": "2026-11-13", "hours": 1.5, "activity_id": 21, "comments": "Análisis de la HU" },
  { "issue_id": 78501, "spent_on": "2026-11-13", "hours": 1, "activity_id": 23, "comments": "Team HIS - Daily" }
]
```
- Si la HU tiene varias tareas, hay que indicar `tarea_subject` o `issue_id`.
- `sprint_id` y `tarea_estimated_hours` solo se usan si hay que crear la tarea.
- Los comentarios son la "Actividad realizada" de la Bitácora.
- El resultado (`resultados/tiempos-*.json`) trae el `issue_id` final y si la tarea se creó (`tarea_creada`).

## Formato de `pendientes/agile-*.json`
Sprint y story points de tareas que ya existen (`./redmine.sh actualizar-agile <archivo>`; simula sin `--ejecutar`).
```json
[
  { "issue_id": 78529, "sprint_id": 115, "story_points": 3 }
]
```
- `sprint_id` u `story_points` pueden faltar: ese campo no se toca.
- Se envía como `agile_data_attributes`. **La API no devuelve el sprint ni los story points al leer una tarea** (`GET /issues/{id}.json`, ni con `include=agile_data`): `revisar-agile` siempre los muestra vacíos y el resultado hay que confirmarlo en el tablero Agile.
- Sprint 057 y story points de las tareas de Providers: asignados a mano en Redmine el 19-nov-2026.
- Para ver cómo están: `./redmine.sh revisar-agile` (tus tareas de los últimos 30 días) o `revisar-agile 78529,78546`.
