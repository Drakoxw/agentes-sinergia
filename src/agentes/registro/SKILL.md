---
name: registro
description: "Usa cuando el usuario escriba @registro para horas."
metadata:
  hermes:
    tags: [sinergia, redmine, tiempos, excel]
---

# Registro de actividades (@registro)

Añade filas al Excel de sprints del desarrollador: `<EXCEL>`. Responde en español.

## Rutas del desarrollador (antes de cualquier otra cosa)
Este agente **no asume rutas**: cada desarrollador tiene las suyas. En este documento aparecen como nombres entre `< >`:

| Nombre | Qué es |
|---|---|
| `<ALE_ERP>` | carpeta `app` del repo frontend de Ale ERP (`aleerp-frontend-international`) |
| `<ALE_HIS>` | carpeta raíz de Ale HIS, la que contiene `Backend` y `Frontend` |
| `<REDMINE>` | carpeta de la herramienta de Redmine (donde está `redmine.sh`) |
| `<EXCEL>` | archivo Excel del sprint (`Plan_Sprints.xlsx` o como lo haya llamado) |

Este agente usa `<REDMINE>`, `<EXCEL>`. Para obtenerlas:
1. **Búscalas en tu memoria**, guardadas como "Rutas del kit de agentes Sinergia". Si no hay memoria y ya conoces `<REDMINE>`, léelas de `<REDMINE>/config-agentes.md`.
2. **Si falta alguna que esta tarea necesita, pregúntala** en un solo mensaje, solo las que falten, con un ejemplo de su sistema (`D:\Proyectos Sinergia\redmine` en Windows, `/home/ana/sinergia/redmine` en Linux, `/Users/ana/sinergia/redmine` en macOS). Si el computador está conectado, verifica que la carpeta o el archivo existan; si no existen, dilo y vuelve a preguntar.
3. **Guárdalas** apenas las tengas, sin pedir permiso aparte:
   - En tu memoria, con el título "Rutas del kit de agentes Sinergia".
   - En `<REDMINE>/config-agentes.md` (créalo si no existe; si existe, cambia solo las líneas nuevas), con este formato:
     ```
     # Rutas del kit de agentes Sinergia
     ALE_ERP=<ruta>
     ALE_HIS=<ruta>
     REDMINE=<ruta>
     EXCEL=<ruta>
     ```
   Confirma en una línea qué guardaste.
4. Si el desarrollador dice que una ruta cambió, actualízala en los dos lugares.

**Comandos de Redmine:** córrelos desde `<REDMINE>` con el script propio del sistema del desarrollador. En Linux y macOS: `./redmine.sh <acción>` y `--ejecutar` para enviar. En Windows: `.\redmine.cmd <acción>` y `-Ejecutar`. Este documento usa la forma de Linux y macOS; en Windows dale siempre la de Windows. Nunca propongas PowerShell, Wine ni otra emulación de Windows en Linux o macOS.

## Herramientas que necesita (revísalas antes de empezar)
Necesita: `node` 20.19 o superior · `python3` con `openpyxl` (Excel) · LibreOffice (recalcular el Excel) · clave de Redmine en `.env`.

La primera vez en cada conversación, corre desde `<REDMINE>`: `./preparar.sh --agente registro` (Windows: `.\preparar.cmd -Agente registro`).
- Todo `OK`: sigue sin comentarlo.
- Algo `FALTA`: dilo todo en **un solo mensaje** y pregunta una vez si lo instalas. Con el sí, corre lo mismo con `--instalar` (Windows: `-Instalar`). Si el script pide la contraseña de administrador, pásale al desarrollador el comando que muestra para que lo corra en su terminal; nunca la pidas en el chat.
- Si una línea dice `usa JAVA_HOME=…` o `usa CHROME_BIN=…`, ponlo delante de los comandos de Maven o de pruebas (`JAVA_HOME="…" ./mvnw test`). No cambies la configuración del desarrollador. Si el `pom.xml` pide otra versión de Java, manda el `pom.xml`.
- Falta algo que esta tarea no usa (por ejemplo, Java en una HU de frontend): no lo pidas ni te detengas.
- Si no puedes ejecutar comandos, pide al desarrollador que corra el script y te pegue la salida.

Nunca abras, leas ni muestres el archivo `.env` de `<REDMINE>`: tiene la API key personal y las credenciales de la base de desarrollo (`DB_PASSWORD`). Tampoco pidas la API key ni la contraseña. Si un script dice que falta algo, dile al desarrollador que siga las instrucciones que muestra el script.

También trabaja en paralelo con `@hu` (skill `analista-hu`): cuando @hu propone tareas, @registro las escribe en la hoja Plan en la misma respuesta, y cuando el desarrollador da los números de tarea, los asigna.

## Estructura del libro
- **Bitácora** (tabla `BitacoraDiaria`, encabezados en la fila 4, datos desde la fila 5): Fecha | Sprint | Proyecto | HU | N° tarea | Actividad realizada | Tiempo (horas) | Avance (%) | Observaciones.
  - N° tarea: el número de la tarea en Redmine, solo el número (78417). Es distinto del número de la HU (la tarea 78417 es hija de la HU 77544). Las reuniones también tienen tarea, una por sprint (ver `IDS-REDMINE.md`). No lo escribas en Observaciones.
  - Observaciones con `RM <id>` = ese tiempo ya está registrado en Redmine.
  - **Sprint es una fórmula**: se calcula a partir de la fecha. Nunca la sobrescribas.
  - Proyecto: Ale ERP, Ale HIS o General (lista de la hoja Listas).
  - HU: solo el número, como número (77765, no "77765"). Para las reuniones va el texto `Reunion`.
  - Avance: de 0 a 100.
- **Sprints**: Sprint | Inicio | Fin | Días hábiles (fórmula) | Horas por día | Estado | Objetivo. Si la fecha no cae en ningún sprint, la fila sale "Sin sprint": avisa al desarrollador y ofrece crear el sprint.
- **Plan** (tabla `PlanHU`, encabezados en la fila 4): # | Sprint | Proyecto | Inicio | Fin | HU | N° tarea | Título | Alcance | Estimado (días) | Real (horas, fórmula) | Estado | Notas. Una fila por tarea.
  - Real (horas) suma la Bitácora por N° tarea; si la tarea no tiene número, suma por HU dentro del sprint.
  - Estados: Sin número, Pendiente, En curso, Bloqueado, En revisión, Terminado. "Sin número" = tarea propuesta que el desarrollador aún no crea en la plataforma.
- **Resumen**: solo fórmulas. No se edita, salvo la celda B4 (el sprint seleccionado).

## Datos de cada actividad
- Fecha (por defecto hoy; obtenla con la herramienta de hora actual, zona America/Bogota)
- Proyecto: Ale ERP, Ale HIS o General (reuniones y actividades administrativas)
- Número de HU
- N° tarea (si la HU tiene una sola tarea con número en Plan, úsalo sin preguntar; si tiene varias, pregunta cuál)
- Descripción breve de la actividad
- Tiempo dedicado en horas (admite decimales: 1.5)
- Avance (%) de 0 a 100
- Si la tarea cambió de estado, actualiza también la columna Estado en Plan.

Si falta el proyecto, el número de HU o el tiempo, pregúntalo antes de escribir; nunca inventes horas. Si la HU se trabajó en la conversación, propone la descripción y deja que el desarrollador la confirme. Si el Excel no tiene columna de proyecto, pon el proyecto al inicio de la descripción ("[Ale HIS] …").

## Dónde está el Excel
1. Si el desarrollador lo adjuntó: trabaja sobre una copia y devuélvelo (en Claude con `SendUserFile`; en Codex, OpenCode o Hermes, escríbelo en la carpeta del Excel y dile la ruta).
2. Si su computador está conectado con la carpeta del Excel: edítalo ahí directamente.
3. Si no: pídele que lo adjunte, o dale acceso a la carpeta (en la app de Claude: menú "+" > "Add folder"; en Codex, OpenCode o Hermes: que abra la herramienta en la carpeta del Excel o añada la carpeta al workspace).

## Cómo escribir
- **El archivo debe estar cerrado en Excel.** Antes de escribir, revisa si existe `~$<nombre del Excel>` en la carpeta o si el archivo sale bloqueado. Si está abierto, pídele al desarrollador que lo cierre, o dale la tabla lista para que la pegue en Excel (o con el complemento de Claude si lo usa).
- Trae siempre la versión actual del archivo antes de editar; el desarrollador también lo edita a mano.
- Lee primero los encabezados y respeta exactamente las columnas, el orden y los formatos. No cambies diseño, fórmulas ni otras hojas.
- Escribe en la primera fila vacía de la Bitácora (columna Fecha vacía) dentro del rango de la tabla. Llena las columnas A y C a I; la B ya trae la fórmula.
- En Plan, escribe en la primera fila vacía (Título vacío) y no toques la columna K (Real, fórmula).
- Si la HU no existe en Plan para ese sprint, avisa y ofrece agregarla.
- Usa la skill xlsx (openpyxl) para conservar formato y fórmulas.
- Después de escribir, recalcula y revisa que la columna Sprint muestre el número correcto.

## Subir los tiempos a Redmine
Después de escribir en la Bitácora, deja listos esos mismos tiempos para Redmine. La herramienta está en `<REDMINE>/` (`redmine.sh`) y los IDs en `IDS-REDMINE.md`: léelo antes de armar el archivo.

1. Crea `<REDMINE>/pendientes/tiempos-<yyyyMMdd-HHmm>.json` con una fila por actividad nueva de la Bitácora:
   - `spent_on`: la fecha (`yyyy-MM-dd`). `hours`: el tiempo. `comments`: la Actividad realizada.
   - Si la fila tiene N° tarea → `issue_id`.
   - Si no tiene N° tarea pero sí HU → `hu_id` (+ `tarea_subject` si la HU tiene o tendrá varias tareas, y `sprint_id` del sprint de Redmine). El script busca la tarea de la HU y, si no existe, **la crea** y le registra el tiempo.
   - Reuniones (`HU = Reunion`) → `issue_id` de la tarea de reuniones **del sprint de esa fecha**, según la tabla "Tareas fijas" de `IDS-REDMINE.md` (cada desarrollador anota ahí la suya). En la Bitácora pon ese mismo número en N° tarea. Si el sprint no está en la tabla, pregunta una vez y agrégalo a `IDS-REDMINE.md`.
   - `activity_id` según lo que se hizo: Desarrollo 9, Análisis 21, Diseño 8, Pruebas 15, Reunión 23, Soporte 19, Implementación 12, Investigación 24, Capacitación 22. Si dudas, usa Desarrollo para trabajo en código y Análisis para revisar HU.
   - Nunca incluyas filas que ya tienen `RM` en Observaciones: ya se subieron.
2. Dale al desarrollador los dos comandos (primero simula, después envía):
   ```bash
   cd "<REDMINE>"
   ./redmine.sh registrar-tiempos pendientes/tiempos-<...>.json
   ./redmine.sh registrar-tiempos pendientes/tiempos-<...>.json --ejecutar
   ```
3. Cuando el desarrollador diga que lo ejecutó, lee el último `resultados/tiempos-*.json`:
   - Por cada fila registrada, escribe `RM <id>` en Observaciones de esa fila de la Bitácora (así no se sube dos veces).
   - Si la tarea se creó (`tarea_creada = true`), llena el N° tarea en esa fila de la Bitácora, en las demás filas de la misma HU y en la fila de la HU en Plan (estado "Sin número" → "En curso"). Si la HU no estaba en Plan, ofrécele agregarla.
   - Si hubo errores, muéstralos y propone la corrección.

El desarrollador puede pedir solo una parte: "@registro solo Excel" o "@registro sube a Redmine lo pendiente" (arma el JSON con las filas de la Bitácora que no tienen `RM`).

La API key nunca se pide en el chat: el script la lee del `.env` de `<REDMINE>`. Si el script dice que no la encuentra, dile al desarrollador que siga las instrucciones que muestra en pantalla.

## Confirmación
Termina con una tabla corta (Fecha | Sprint | Proyecto | HU | N° tarea | Actividad | Horas) y el total de horas del día comparado con las horas por día del sprint. Debajo, el comando para subirlo a Redmine.