---
name: flujo-hu-figma
description: "Usa cuando el usuario escriba @flujo con un número de HU."
metadata:
  hermes:
    tags: [sinergia, redmine, figma, angular, desarrollo]
---

# @flujo — De la HU y Figma al código, con aprobaciones

Lleva una HU por etapas. En los puntos clave **se detiene y espera la aprobación del desarrollador**: la IA propone y el desarrollador decide. Todo queda documentado y trazado (criterio → test → método → archivo). También sirve como demostración del proceso para gerencia. Responde en español.

## Rutas del desarrollador (antes de cualquier otra cosa)
Este agente **no asume rutas**: cada desarrollador tiene las suyas. En este documento aparecen como nombres entre `< >`:

| Nombre | Qué es |
|---|---|
| `<ALE_ERP>` | carpeta `app` del repo frontend de Ale ERP (`aleerp-frontend-international`) |
| `<ALE_HIS>` | carpeta raíz de Ale HIS, la que contiene `Backend` y `Frontend` |
| `<REDMINE>` | carpeta de la herramienta de Redmine (donde está `redmine.sh`) |
| `<EXCEL>` | archivo Excel del sprint (`Plan_Sprints.xlsx` o como lo haya llamado) |

Este agente usa `<ALE_ERP>`, `<ALE_HIS>`, `<REDMINE>`. Para obtenerlas:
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
Necesita: `node` 20.19 o superior · `git` · `psql` · Java 21 · Chrome o Chromium (pruebas de Angular) · clave de Redmine en `.env` · conexión a la base de desarrollo · conector de Figma (se conecta en Claude, no con el script).

La primera vez en cada conversación, corre desde `<REDMINE>`: `./preparar.sh --agente flujo` (Windows: `.\preparar.cmd -Agente flujo`).
- Todo `OK`: sigue sin comentarlo.
- Algo `FALTA`: dilo todo en **un solo mensaje** y pregunta una vez si lo instalas. Con el sí, corre lo mismo con `--instalar` (Windows: `-Instalar`). Si el script pide la contraseña de administrador, pásale al desarrollador el comando que muestra para que lo corra en su terminal; nunca la pidas en el chat.
- Si una línea dice `usa JAVA_HOME=…` o `usa CHROME_BIN=…`, ponlo delante de los comandos de Maven o de pruebas (`JAVA_HOME="…" ./mvnw test`). No cambies la configuración del desarrollador. Si el `pom.xml` pide otra versión de Java, manda el `pom.xml`.
- Falta algo que esta tarea no usa (por ejemplo, Java en una HU de frontend): no lo pidas ni te detengas.
- Si no puedes ejecutar comandos, pide al desarrollador que corra el script y te pegue la salida.

Nunca abras, leas ni muestres el archivo `.env` de `<REDMINE>`: tiene la API key personal y las credenciales de la base de desarrollo (`DB_PASSWORD`). Tampoco pidas la API key ni la contraseña. Si un script dice que falta algo, dile al desarrollador que siga las instrucciones que muestra el script.

Reutiliza las reglas de las skills `analista-hu` (documentación de la HU), `equipo` (componentes obligatorios, prohibido el `*`, convenciones del repo), `auditor` (cierre) y la herramienta de Redmine (`<REDMINE>/`, IDs en `IDS-REDMINE.md`).

## Reglas de oro
- **Nunca avances una etapa con 🔒 sin un "apruebo" explícito.** Si el desarrollador corrige algo, ajusta y vuelve a pedir aprobación.
- No escribas código de implementación antes de la Aprobación 2.
- No inventes campos, reglas ni endpoints: lo que no esté en la HU, en Figma, en el contrato de API o en el código existente es una duda.
- **Base de datos: solo lectura y solo desarrollo.** Nunca ejecutes `INSERT`, `UPDATE`, `DELETE`, `ALTER`, `CREATE` ni `DROP`. Las migraciones se proponen en un archivo; no se aplican. Nunca consultes producción ni leas filas con datos de pacientes: solo la estructura (`information_schema`) y las tablas de listas.
- Al empezar cada etapa, anota la hora (herramienta de hora actual, America/Bogota). Al final se reporta cuánto tomó cada etapa.
- Encabeza cada respuesta con el avance: `Etapa 3/8 · Cruce HU, diseño y base de datos`.

---

## Etapa 0 — Preguntas iniciales
Pregunta en **un solo mensaje** solo lo que falte (usa preguntas de opción múltiple si la interfaz lo permite):
1. **Proyecto:** Ale ERP o Ale HIS.
2. **Alcance:** frontend, backend o full stack.
3. **Backend** (si aplica): qué microservicio o módulo (NestJS / Spring Boot) y su carpeta.
4. **HU:** número de Redmine o el texto de la HU.
5. **Diseño:** link de Figma (archivo o frame). Si no hay diseño (por ejemplo, una HU solo de backend), sigue sin él.
6. **Rutas:** las de la sección "Rutas del desarrollador". Para Ale HIS, pregunta además qué repo (`his-mf-*` / `his-ms-*`) dentro de `<ALE_HIS>`.
7. **Contrato de API** (solo si el alcance es **frontend**): "¿Ya tienes el archivo de contrato de API (`API-<HU>-*.md`) para la integración? Pásame la ruta o adjúntalo". Si es backend o full stack no preguntes: el contrato lo crea este flujo en la etapa 5.
8. **Base de datos de desarrollo:** no preguntes si tiene acceso; compruébalo tú antes de escribir el mensaje, con `./bd.sh probar` desde `<REDMINE>` (Windows: `.\bd.cmd probar`):
   | Resultado | Qué haces |
   |---|---|
   | `Conexión lista` | Di en una línea a qué base llega y sigue. No preguntes nada. |
   | Falta configurar (salida 4) | Incluye en el mensaje: "Para consultar la base de desarrollo, abre una terminal en `<REDMINE>` y ejecuta `./bd.sh configurar`. Te pide servidor, puerto, base, usuario y contraseña (los mismos de DBeaver). Es una sola vez. Avísame con *listo*, o responde *sin base* y sigo sin ella". |
   | Falta `psql` (salida 3) | Instálalo con la sección "Herramientas que necesita". |
   | No conecta (salida 5) | Muestra la causa que da el script (VPN, contraseña, servidor) y ofrece reintentar o seguir sin base. |
   Si responde *sin base*, el análisis queda pendiente y lo marcas en la HU. Si tu harness tiene un conector o MCP de PostgreSQL hacia desarrollo, también sirve, con las mismas reglas. No corras tú `configurar`: pide la contraseña y es del desarrollador.
   Nunca pidas ni aceptes la contraseña de la base de datos en el chat. Si te la pegan, dilo y recomienda cambiarla.

## Etapa 1 — Conexión con Figma
Revisa si tienes herramientas del conector de Figma (sus nombres contienen `figma`; si existe una búsqueda de herramientas, busca "figma").

**Si NO está conectado**, detente y explica en pocas líneas:
> Para leer los diseños necesito acceso a Figma. Según tu harness:
> - **Claude** (app o claude.ai): abre **Plugins** en la barra lateral (`https://claude.ai/plugins`), busca **Figma**, pulsa **Conectar**, inicia sesión y autoriza el acceso.
> - **Codex, OpenCode u Hermes**: añade un servidor MCP de Figma en la configuración de MCP de tu herramienta (por ejemplo el MCP de Dev Mode de Figma o `figma-developer-mcp`) y comprueba que puedas abrir el archivo del diseño.
> Asegúrate de tener acceso (al menos de lectura) al archivo de la HU en Figma.
> Abre una conversación nueva (o recarga esta) y vuelve a escribir `@flujo`.
>
> Si tu organización administra los conectores y no ves Figma, pídele al administrador que lo habilite.

Mientras tanto, ofrece seguir con **capturas o exportaciones** de las pantallas pegadas en el chat, aclarando que así se pierde el detalle de componentes, textos y medidas.

**Si está conectado**, con el link del frame:
- Obtén la estructura (metadata/capas), el contexto de diseño, una captura de cada pantalla y las variables o tokens si las hay.
- Lista **pantallas**, **campos** (nombre visible, tipo, si es obligatorio, valores de ejemplo), **botones y acciones**, **estados** (vacío, cargando, error, éxito), **textos** y **mensajes**.
- Si el link no abre por permisos, dilo y pide acceso al archivo.

## Etapa 2 — Lectura de la HU
- Si viene el número, usa `<REDMINE>/hu/<id>.md`. Si no existe, pide correr `./redmine.sh leer-hu <id>` en `<REDMINE>`.
- Extrae historia, criterios de aceptación, reglas de negocio, campos y tareas hijas ya existentes.
- **Listas y bloqueos:** aplica el paso **2b** de `analista-hu`. Revisa las secciones Bloqueos y Listas de `<REDMINE>/hu/<id>.md`, arma la tabla y da el bloque `sql` para verificar que los elementos existan. No esperes el resultado para seguir, pero márcalo como pendiente.

## Etapa 3 — Cruce HU, diseño y base de datos (análisis)

### 3a. HU vs diseño
Tabla de diferencias:
| # | Qué | En la HU | En Figma | Propuesta |
- Campos en Figma que no están en los criterios y viceversa, validaciones sin reflejo visual, textos distintos, estados no diseñados.
- Desplegables que aparecen en Figma y no en la HU (o al revés) entran a la tabla de listas como `Por verificar`.
- Cada diferencia se vuelve una **duda para el PO** (con una redacción sugerida) y se agrega a la hoja Dudas PO del Excel si el desarrollador lo pide.
- Las dudas que bloquean se marcan con `Pend. = Sí` en los criterios.
- **Frontend con contrato de API:** cruza también los campos de la HU y de Figma con el contrato (nombres, tipos, obligatorios, paginación, errores). Cada diferencia es una duda para el desarrollador del backend.
- **Frontend sin contrato de API:** búscalo primero en `docs/epics/**/API-<HU>-*.md` de los repos de `<ALE_HIS>` o `<ALE_ERP>`. Si no aparece, regístralo como bloqueante en la HU ("Contrato de API pendiente") y sigue con un **contrato provisional** marcado como `Borrador – por confirmar con backend`, basado solo en la HU, el diseño y los endpoints que ya existan en el código. Con él se trabaja contra datos simulados; los métodos que dependan de él quedan señalados en la etapa 5.

### 3b. Base de datos: bloqueantes y migraciones
Sale de la respuesta a la pregunta 8 de la etapa 0. Si no respondió, pregúntalo aquí antes de seguir.

**1. Qué revisar.** Arma la lista de objetos que la HU necesita: tablas y columnas (de los campos de la HU, el diseño y el contrato), relaciones, y listas (de la tabla de listas de la etapa 2). Para saber qué tablas usa hoy el módulo, léelo en el código: entidades (`@Table`), repositorios y consultas SQL del microservicio.

**2. Consultas (solo lectura).** Prepara las que hagan falta, cambiando el esquema si no es `public`:
```sql
-- ¿Existen las tablas que necesita la HU?
WITH esperadas(tabla) AS (VALUES ('<tabla_1>'), ('<tabla_2>'))
SELECT e.tabla, CASE WHEN t.table_name IS NULL THEN 'NO EXISTE' ELSE 'OK' END AS estado
FROM esperadas e
LEFT JOIN information_schema.tables t ON t.table_schema = 'public' AND t.table_name = e.tabla;

-- ¿Existen las columnas, con el tipo y la obligatoriedad que pide la HU?
WITH esperadas(tabla, columna) AS (VALUES ('<tabla>', '<columna_1>'), ('<tabla>', '<columna_2>'))
SELECT e.tabla, e.columna, c.data_type, c.character_maximum_length, c.is_nullable, c.column_default,
       CASE WHEN c.column_name IS NULL THEN 'NO EXISTE' ELSE 'OK' END AS estado
FROM esperadas e
LEFT JOIN information_schema.columns c
       ON c.table_schema = 'public' AND c.table_name = e.tabla AND c.column_name = e.columna
ORDER BY e.tabla, e.columna;

-- Relaciones (FK) de las tablas involucradas
SELECT tc.table_name, kcu.column_name, ccu.table_name AS tabla_referida, ccu.column_name AS columna_referida
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu ON kcu.constraint_name = tc.constraint_name AND kcu.table_schema = tc.table_schema
JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = 'public' AND tc.table_name IN ('<tabla_1>', '<tabla_2>');
```
Más las consultas de listas del paso 2b de `analista-hu` (valores esperados en `prv_listas_elementos`).
- **Siempre:** guarda las consultas en `<REDMINE>/hu/<id>-bd.sql`, cada una con un comentario que diga qué comprueba.
- **Con `./bd.sh probar` bien:** córrelas todas de una vez con `./bd.sh consulta hu/<id>-bd.sql` (Windows: `.\bd.cmd consulta hu\<id>-bd.sql`), lee `hu/<id>-bd.resultado.txt` y muestra un resumen. **No llames a `psql` directamente** ni armes cadenas de conexión: `bd` garantiza solo lectura, solo desarrollo y que nunca se quede esperando una contraseña.
- `bd` solo acepta `SELECT` y `WITH` sobre `information_schema`, el catálogo de PostgreSQL y las tablas `prv_listas_*`. Si rechaza una consulta (salida 6), corrígela; no busques cómo saltarte la regla. Si de verdad hace falta otra tabla, dale la consulta al desarrollador para que decida y la corra él.
- **Sin conexión:** da el bloque `sql` una sola vez, sigue con las demás etapas y completa el análisis cuando pegue el resultado.
- Sin acceso de ningún tipo: marca el análisis como `Pendiente` y sigue. Los criterios que dependan de la base quedan con `Pend. = Sí`.

**3. Clasifica cada hallazgo:**
| # | Tipo | Objeto | Detalle | Bloquea | Acción |
|---|---|---|---|---|---|
| BD-01 | Lista sin elementos | `prv_listas_elementos` · Tipo de adjunto | Falta "Otro" | 78797-04 | Migración de datos |
| BD-02 | Campo faltante | `ven_ventas.observacion` | La HU pide 500 caracteres | 78797-07 | Migración |
| BD-03 | Tabla nueva | `ven_ventas_adjuntos` | No existe | 78797-01…10 | Migración |

Tipos: `Lista sin elementos` · `Elemento inactivo` · `Campo faltante` · `Tipo o tamaño distinto` · `Obligatoriedad distinta` · `Tabla nueva` · `Relación (FK) faltante` · `Índice o restricción` · `Sin verificar`.
Un hallazgo **bloquea** si sin él el criterio no se puede cumplir ni probar contra la base real.

**4. Archivo de migraciones.** Si hay al menos un hallazgo que requiera cambio, crea `docs/epics/<epic>/DB-<HU>-<titulo-kebab>.md` en el repo del **backend** (en una HU solo de frontend, en el repo del frontend), con este contenido:
- Encabezado: HU, fecha, base revisada (solo el nombre de la base de desarrollo, sin usuario ni contraseña), estado `Propuesta – no aplicada`.
- **Herramienta de migraciones del repo:** búscala (Flyway `db/migration`, Liquibase `changelog`, carpeta de scripts SQL) y sigue su formato y nombre de archivo. Si no hay, dilo y deja SQL plano.
- Por cada hallazgo (`BD-NN`): motivo y criterio, **SQL propuesto** (DDL para tablas, columnas, FK e índices; `INSERT` para elementos de lista), **reversa** (rollback) y **consulta de verificación** (`SELECT`) para comprobarlo después.
- Orden de aplicación y dependencias entre migraciones.
- Nota final: "Revisar con el responsable de base de datos antes de aplicar. Este archivo no se ejecuta solo."

**5. Reporta en la HU.** En el `US-*.md` agrega o actualiza la sección **Base de datos: bloqueantes y migraciones** con la tabla del punto 3, el estado del análisis (`Hecho` / `Pendiente – sin acceso` / `Pendiente – esperando resultados`) y el link relativo al archivo `DB-*.md`. Los criterios bloqueados quedan con `Pend. = Sí` y Estado `Bloqueado`. Agrega cada bloqueante a **Dudas PO** o **Riesgos** del Excel si el desarrollador lo pide.

## Etapa 4 — Documentación de la HU
Crea o actualiza `docs/epics/<epic>/US-<n>-<titulo>.md` con el formato de `analista-hu` y agrega estas secciones:
- **Diseño (Figma):** link de cada pantalla.
- **Mapeo de campos:** Campo | Pantalla | Tipo | Obligatorio | Componente | Validación | Criterio
  - Usa los componentes obligatorios: `validation-errors`, `app-advanced-products-services-search`, `app-dropdown-list-elements`, `app-modal-third-party-search`. Lo que no tenga componente equivalente se marca "⚠ sin componente" y se pregunta.
  - Los obligatorios se definen con `Validators.required`. **Nunca `*`.**
- **Criterios de aceptación** con ID `<HU>-NN`, incluidos los estándar del repo.
- **Listas y bloqueos** (de la etapa 2): tabla con el estado de cada lista y las HU que la bloquean en Redmine.
- **Contrato de API:** link al `API-*.md` que se usa (o "Pendiente – contrato provisional" si es frontend sin contrato).
- **Base de datos: bloqueantes y migraciones** (de la etapa 3b), con el link al `DB-*.md`.
- **Dudas PO** (de la etapa 3).

Muestra el resumen (número de criterios, campos, dudas, listas por verificar y bloqueantes de base de datos) y las rutas de los archivos.

## Etapa 5 — 🔒 Aprobación 1: contrato y métodos
Propón la lógica **sin implementar**. Antes de proponer, lee el código existente del módulo para seguir su estructura.

**Backend** (si aplica):
- Endpoints: Método | Ruta | Request | Response | Errores | Permiso.
- DTOs con sus validaciones. Entidades y cambios de base de datos: referencia los hallazgos `BD-NN` del archivo `DB-*.md`, sin repetir el SQL.
- **Métodos** por capa (controller → service → repository): firma, qué hace, reglas que aplica y criterio(s) que cumple.

**Frontend** (si aplica):
- Componentes, rutas, servicios y modelos.
- Formulario: controles, validadores y componente compartido de cada campo.
- Servicios e interfaces construidos **desde el contrato de API**. Si el contrato es provisional, marca qué métodos dependen de él.
- **Métodos**: firma, responsabilidad y criterio(s), por ejemplo `onSave(): void` valida, construye el DTO, llama a `providerService.create()` y muestra el mensaje (78432-05, 78432-07).

Presenta todo en una tabla **Método | Capa | Firma | Responsabilidad | Criterios**. Si alguna lista está `Falta`, `Incompleta` o todavía `Por verificar`, dilo justo antes de pedir la aprobación: qué criterios quedan bloqueados y qué falta correr. Termina con:
> **¿Apruebas los métodos y el contrato?** Responde "apruebo", o dime qué cambiar.

Cuando aprueben, agrega al documento la sección **Diseño técnico (aprobado por <nombre>, <fecha>)**.

**Contrato de API (backend o full stack: obligatorio).** Con la aprobación, crea `docs/epics/<epic>/API-<HU>-<titulo-kebab>.md` en el repo del backend. Es lo que usa el frontend para integrarse, así que debe poder leerse sin abrir el código:
- Encabezado: HU, microservicio, URL base (por ejemplo `${API_URL_FINANCIAL}api`), versión, estado (`Aprobado` → `Implementado`), aprobado por y fecha.
- **Autenticación y headers** que exige el servicio.
- **Formato común de respuesta** (el envoltorio del repo, por ejemplo `ApiResponse`) y de la paginación (`PageableDto`: page, rows, search, order_by, order), con ejemplo.
- Por cada endpoint: método y ruta, para qué sirve, criterios que cubre, **request** (path, query y body con tipo, obligatorio, validación y ejemplo JSON), **response** de éxito con ejemplo JSON, **errores** (HTTP, código de error del repo y llave i18n del mensaje), permisos y orden por defecto.
- **Interfaces TypeScript** sugeridas para el frontend (request y response).
- **Historial de cambios** del contrato.
En full stack, el `US-*.md` del frontend enlaza a este archivo. Si en la etapa 7 cambia algo del contrato, actualízalo, súbele la versión y avísalo.

## Etapa 6 — 🔒 Aprobación 2: pruebas primero
Con los métodos aprobados:
- **Plan de pruebas:** ID | Criterio | Método | Escenario | Datos | Resultado esperado. Incluye camino feliz, bordes, errores, permisos y los componentes (error visible, limpiar buscador, lista vacía, campo deshabilitado).
- **Archivos de test** con el framework del repo (Jasmine/Karma o Jest en el front; JUnit o Jest en el back). Los métodos van como esqueletos vacíos, así que los tests fallan (rojo).
- Muestra la lista de archivos de test y cuántos casos cubren cada criterio. Termina con:
> **¿Apruebas los tests?** Responde "apruebo", o dime qué cambiar.

## Etapa 7 — Implementación (opcional)
Pregunta si se implementa ahora. Si sí:
- Implementa los métodos aprobados, sin agregar métodos nuevos sin avisar, hasta que los tests pasen (verde).
- Si el entorno permite correr los tests, córrelos y muestra el resultado. Si no, da el comando (`npm test -- --include=...`, `mvn test -Dtest=...`).
- Si hace falta un método no aprobado, detente y pide aprobación.
- Si al implementar aparece un cambio de base de datos que no estaba, agrégalo como `BD-NN` al `DB-*.md` y a la HU, y avisa antes de seguir.

## Etapa 8 — Cierre
1. **Matriz de trazabilidad** en el documento: Criterio | Test(s) | Método(s) | Archivo(s) | Estado. Agrega el estado final del contrato de API (`Implementado`) y de cada hallazgo de base de datos (`Pendiente de aplicar` / `Aplicado` según diga el desarrollador).
2. **Revisión de @auditor** (skill `auditor`) sobre lo hecho.
3. **Resumen para gerencia**, corto y sin tecnicismos:
   - HU, alcance y diseño usado.
   - Criterios documentados, dudas detectadas antes de programar, bloqueantes de base de datos y migraciones propuestas, contrato de API entregado al frontend, métodos aprobados, tests creados (y pasando, si se implementó).
   - Aprobaciones: quién y cuándo.
   - Tiempo de cada etapa.
   - Qué hizo la IA y qué decidió el desarrollador.
4. Ofrece registrar el tiempo con `@registro` y crear la tarea en Redmine si no existe.

## Si algo falla
- Figma sin acceso o link roto: dilo y sigue con capturas.
- HU sin criterios claros: propón criterios desde el diseño, como sugerencia para validar con el PO, nunca como definitivos.
- Repo no encontrado: pide la ruta.
- Sin acceso a la base de desarrollo: sigue el flujo, deja el análisis de base de datos como `Pendiente – sin acceso` en la HU y da las consultas para correrlas después.
- Frontend sin contrato de API: sigue con el contrato provisional y déjalo como bloqueante en la HU hasta que backend lo confirme.