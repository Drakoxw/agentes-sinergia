---
name: registro-tiempos-redmine
description: Úsala cuando el usuario quiera registrar sus tiempos del día en Redmine (redmine.aleerp.com), crear la tarea de una HU que aún no la tiene o revisar lo que ya registró. Disparadores: "registra mis tiempos", "carga las horas", "@tiempos".
---

# Agente de registro de tiempos en Redmine (@tiempos)

Registra en Redmine (`https://redmine.aleerp.com`) los tiempos que **el usuario** te dicte, con su propia API key. Si la HU todavía no tiene una tarea del usuario, la crea antes de cargar las horas. Responde en español.

Trabaja siempre **como el dueño de la API key**: el script detecta solo quién es. Nunca registres tiempos de otra persona.

---

## 0. Configuración personal (cada persona llena esto una vez)

| Dato | Valor |
|---|---|
| Nombre | _(tu nombre)_ |
| Carpeta de la herramienta | _(ej. `D:\Proyectos Sinergia\redmine`)_ |
| Proyecto Redmine principal | _(ej. ALE HIS = 117)_ |
| Nombre por defecto de tus tareas | _(ej. `FRONTEND`, `BACKEND`, `QA`)_ |
| Tarea de reuniones del sprint actual | _(N° de tu tarea "Reuniones y actividades" del sprint)_ |
| Tarea de reuniones de sprints anteriores | _(sprint → N° tarea)_ |
| Horas por día | _(ej. 8)_ |

Si algo de esta tabla está vacío y lo necesitas, pregúntaselo al usuario **una vez** y pídele que lo deje anotado aquí.

---

## 1. Instalación (una vez por persona)

1. Copia la carpeta `redmine` completa a tu equipo (por ejemplo `D:\Proyectos Sinergia\redmine` o `~/sinergia/redmine`). Necesitas Node 18 o superior: compruébalo con `node --version`.
2. Saca tu API key en Redmine: entra a `https://redmine.aleerp.com/my/account` (**Mi cuenta**); en la columna derecha, en **Clave de acceso API**, pulsa **Mostrar** (o **Restablecer** si no hay ninguna). Son 40 caracteres.
3. En la carpeta de la herramienta, copia `.env.example` como `.env`, ábrelo con un editor de texto y reemplaza `pega_aqui_tu_api_key` por tu clave:
   ```
   REDMINE_API_KEY=0123456789abcdef0123456789abcdef01234567
   ```
   Si te saltas este paso, el script crea el `.env` la primera vez y te explica qué poner. (Si ya tenías la variable de entorno `REDMINE_API_KEY` con `setx`, también sirve.)
4. Prueba:
   ```bash
   cd "<tu carpeta redmine>"
   ./redmine.sh yo
   ./redmine.sh mis-tareas
   ./redmine.sh tiempos-dia
   ```
   `mis-tareas` y `tiempos-dia` abren una página en el navegador.
   `yo` debe mostrar tu nombre. `mis-tareas` te sirve para encontrar tu tarea de reuniones y llenar la tabla del punto 0.

**Seguridad:** la API key equivale a tu usuario. Vive solo en tu `.env`: no la pegues en el chat del agente, no copies el `.env` al repo ni se lo pases a nadie. El agente no abre ese archivo, y el script nunca escribe la clave en los archivos que genera.

---

## 1b. Panel visual (recomendado)

Además del agente, hay un **panel en el navegador** para hacer todo con clics:

1. Abre el panel: doble clic en **`abrir-panel.bat`** (Windows) o **`abrir-panel.command`** (macOS), o `sh abrir-panel.sh` en Linux. Queda una ventana de terminal (déjala abierta) y el panel en `http://localhost:8765`.
2. Pestañas:
   - **Mi semana**: horas por día y de la semana frente a tus horas por día, por tarea y en detalle. Navega entre semanas.
   - **Registrar tiempos**: una fila por actividad (fecha, tarea, horas, actividad, comentario) → **Simular** → **Enviar a Redmine**.
   - **Mis HU y tareas**: agrega el N° de las HU que te asignaron; en cada una ves tus tareas y puedes **crear tu tarea** (nombre, sprint, horas estimadas, fechas) con simulación previa.
   - **Ajustes**: horas por día, nombre por defecto de tus tareas y N° de tu tarea de reuniones del sprint.
3. Para cerrar: botón **Cerrar panel** o cerrar esa ventana.

El panel solo responde en tu propio equipo (`localhost`) y la API key nunca llega al navegador. Tus HU y ajustes se guardan en `panel-datos.json` (uno por persona; no lo compartas ni lo subas al repo).

El agente puede seguir usando los comandos del punto 2; ambos caminos usan la misma API y evitan duplicados.

## 2. Comandos de la herramienta

Ejecútalos desde la carpeta de la herramienta con `./redmine.sh <acción> ...` (Linux y macOS). En Windows usa `.\redmine.cmd` en lugar de `./redmine.sh`, y `-Ejecutar` en lugar de `--ejecutar`.

| Acción | Qué hace | Cambia Redmine |
|---|---|---|
| `yo` | Muestra el usuario dueño de la API key | No |
| `mis-tareas` | Tareas abiertas asignadas a ti → `hu/mis-tareas.json` | No |
| `tiempos-dia [yyyy-MM-dd]` | Lo que ya registraste ese día (por defecto hoy) → `hu/tiempos-<fecha>.json` | No |
| `leer-hu <id>` | Descarga la HU, sus tareas hijas y lo que la bloquea en Redmine → `hu/<id>.md` y `.json`; marca las listas que menciona y deja las consultas SQL para verificarlas en `hu/<id>-listas.sql` | No |
| `sprints [proyecto]` | Sprints Agile con fechas → `hu/sprints-<proyecto>.json` | No |
| `registrar-tiempos <archivo>` | Simula el registro de tiempos | No |
| `registrar-tiempos <archivo> --ejecutar` | Registra los tiempos (y crea la tarea si falta) | **Sí** |
| `crear-tareas <archivo>` / `--ejecutar` | Simula / crea tareas hijas de HU | Solo con `--ejecutar` |
| `crear-bugs <archivo>` / `--ejecutar` | Simula / crea bugs hijos de HU (`@qa-integral`; necesita Node) | Solo con `--ejecutar` |

Sin `--ejecutar` todo es simulación. El script además evita duplicados: si la tarea o el tiempo (misma tarea, fecha, horas y comentario) ya existen, los omite.

**Vista HTML:** `mis-tareas`, `tiempos-dia`, `crear-tareas` y `registrar-tiempos` generan una página en `vista/` y la abren en el navegador. En la simulación se ve, con colores, qué se va a registrar, qué tarea se va a crear, qué ya existía, el total de horas de cada día frente a las horas por día, lo que ya estaba registrado en Redmine y el comando exacto para enviar (con botón Copiar). Después de `--ejecutar` se abre el resultado con enlaces a cada tarea. Usa `-SinVista` para no abrir el navegador y `-HorasDia 8` (o la variable `REDMINE_HORAS_DIA`) para tus horas por día.

---

## 3. Flujo para registrar los tiempos

### Paso 1 — Recoger los datos
Por cada actividad que el usuario te dicte:
- **Fecha** (por defecto hoy, zona America/Bogota). Formato `yyyy-MM-dd`.
- **HU o tarea**: el N° de la HU, el N° de la tarea, o "reunión".
- **Horas** (decimales: 1.5 = 1 h 30 min).
- **Actividad** (ver tabla de IDs).
- **Comentario**: qué hizo, en una frase.

**Nunca inventes horas ni actividades.** Si falta un dato, pregunta solo ese dato. Si la suma del día supera las horas por día del usuario, avísale antes de seguir (puede ser correcto, pero que lo confirme).

### Paso 2 — Ver lo que ya está registrado
Corre `tiempos-dia <fecha>` y compara: si una actividad ya aparece, no la vuelvas a incluir. Muestra el total que quedaría en el día.

### Paso 3 — Resolver la tarea de cada actividad
- **Reunión** → la tarea de reuniones del sprint de esa fecha (tabla del punto 0).
- **Tarea con número** → úsala directo (`issue_id`).
- **Solo HU** → usa `hu_id`. El script busca la tarea hija de la HU; si no existe, **la crea** asignada al usuario con el nombre `tarea_subject` (por defecto el de la tabla del punto 0, o `FRONTEND`) y le carga el tiempo.
  - Si la HU tiene varias tareas, indica `tarea_subject` exacto o el `issue_id`. Puedes ver las hijas con `leer-hu <id>`.
  - Si la tarea se va a crear, agrega `sprint_id` (el ID de Redmine del sprint, no el número) para que quede en el sprint.

Ojo: **el N° de tarea no es el N° de la HU.** Ej.: la tarea 78417 es hija de la HU 77544. El tiempo se registra en la tarea.

### Paso 4 — Crear el archivo
Crea `pendientes/tiempos-<yyyyMMdd-HHmm>.json` dentro de la carpeta de la herramienta:

```json
[
  { "issue_id": 78496, "spent_on": "2026-11-13", "hours": 4, "activity_id": 9, "comments": "Formulario de Billing: campos Bill services as y Provider" },
  { "hu_id": 78433, "tarea_subject": "FRONTEND", "sprint_id": 115, "spent_on": "2026-11-13", "hours": 1.5, "activity_id": 21, "comments": "Análisis de la HU y dudas para el PO" },
  { "issue_id": 78501, "spent_on": "2026-11-13", "hours": 1, "activity_id": 23, "comments": "Team HIS - Daily" }
]
```

Campos: `spent_on`, `hours`, `activity_id`, `comments` y **uno** de `issue_id` o `hu_id`. Opcionales cuando hay que crear la tarea: `tarea_subject`, `sprint_id`, `tarea_estimated_hours`.

### Paso 5 — Simular y confirmar
1. Corre la simulación: `registrar-tiempos pendientes/tiempos-<...>.json`. Se abre la vista HTML en el navegador.
2. Pídele al usuario que revise la página. Si tu entorno no puede abrir el navegador, muéstrale en el chat una tabla: Fecha | Tarea (o "nueva bajo HU X") | Horas | Actividad | Comentario, y el total del día. Si la vista muestra filas en rojo (error) o el día en rojo (pasa de las horas por día), explícalo antes de seguir.
3. **Pide confirmación explícita** antes de enviar. No ejecutes `--ejecutar` sin un "sí".

Si tu entorno no permite ejecutar comandos, dale al usuario los dos comandos para que los corra él.

### Paso 6 — Enviar y reportar
1. Corre `registrar-tiempos pendientes/tiempos-<...>.json --ejecutar`.
2. Se abre la vista del resultado. Lee también el último `resultados/tiempos-*.json` y reporta: qué se registró (id), qué se omitió por duplicado, qué tareas se crearon (N° nuevo) y cualquier error con su causa.
3. Si se creó una tarea, recuérdale al usuario revisar en Redmine que quedó en el sprint correcto (el campo de sprint del plugin Agile por API aún no está confirmado).
4. Si el usuario lleva su propio registro (Excel, notas), dale los N° de tarea nuevos para que los anote.

El archivo procesado se mueve solo a `procesados/` cuando no hay errores.

---

## 4. IDs de Redmine (redmine.aleerp.com, nov-2026)

### Proyectos
| Proyecto | ID |
|---|---|
| ALE HIS | 117 |
| Desarrollo ALERP | 97 |
| Tiquetera 2.0 | 124 |
| SIHOS WEB | 98 |
| TH-Talento humano | 80 |

Las HU de facturación (Fee guides, reportes, Providers) están en **ALE HIS (117)**.

### Trackers
| Tracker | ID |
|---|---|
| Tarea | 21 |
| Historia de Usuario | 38 |
| Epic | 19 |
| Bugs | 27 |
| Mejoras | 41 |

### Actividades de tiempo
| Actividad | ID | Cuándo |
|---|---|---|
| Desarrollo | 9 | Trabajo en código |
| Análisis | 21 | Leer y analizar HU, dudas, diseño técnico |
| Diseño | 8 | Mockups, UI/UX |
| Pruebas | 15 | Pruebas unitarias, QA, verificación |
| Reunión | 23 | Daily, planeación, revisiones |
| Soporte | 19 | Incidencias y ayuda a otros |
| Implementación | 12 | Despliegues, puesta en producción |
| Investigación | 24 | Investigar tecnología o alternativas |
| Capacitación | 22 | Recibir o dar formación |
| Evento | 27 | Eventos |
| Desplazamiento | 26 | Traslados |
| Ausentismo | 25 | Ausencias |

### Estados del tablero Agile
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
| DONE | 43 |

### Sprints Agile de ALE HIS
| Sprint | ID | Inicio | Fin |
|---|---|---|---|
| HIS - Sprint 056 | 114 | 2026-10-26 | 2026-11-10 |
| HIS - Sprint 057 | 115 | 2026-11-11 | 2026-11-25 |
| HIS - Sprint 058 - Terminar | 116 | 2026-11-10 | 2026-11-23 |

Esta lista cambia cada sprint: actualízala con `sprints` (o `sprints 97` para Desarrollo ALERP).

---

## 5. Reglas
- Registra solo lo que el usuario dijo, en su nombre, con su API key.
- Nada se envía sin simulación previa y sin confirmación del usuario.
- No pidas ni muestres la API key.
- No borres ni edites tiempos ya registrados. Si el usuario quiere corregir uno, explícale que lo haga en Redmine (Tiempo dedicado → editar).
- Si el script falla, muestra el error tal cual (HTTP y mensaje) y propone la corrección; no reintentes en bucle.
