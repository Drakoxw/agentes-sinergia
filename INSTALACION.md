# Instalación del kit de agentes Sinergia (paso a paso)

Guía para dejar funcionando en tu equipo los agentes `@sinergia-manager`, `@sinergia-lider`, `@sinergia-dev/@sinergia-qa/@sinergia-uiux/@sinergia-sec`, `@sinergia-hu`, `@sinergia-flujo`, `@sinergia-auditor` y `@sinergia-registro`, además de la herramienta de Redmine. Sirve para **Windows, Linux y macOS**. Toma entre 20 y 30 minutos.

> **Antes de empezar, ten a mano:**
> - Tu cuenta de Claude, en la organización de Sinergia.
> - La **app de escritorio de Claude** o **Claude Code** (terminal). Necesitas una de las dos para que los agentes lean tus repos y escriban los documentos.
> - **Node 18 o superior** (el mismo que usas para Angular o NestJS). Compruébalo con `node --version`; si no lo tienes, instala la versión LTS desde `https://nodejs.org`.
> - Tu usuario de Redmine (`https://redmine.aleerp.com`).
> - Acceso de lectura al archivo de Figma del proyecto (solo para `@sinergia-flujo`).
> - El archivo **`Kit-Agentes-Sinergia.zip`**.

---

## Paso 1 · Descomprime el kit

1. Copia `Kit-Agentes-Sinergia.zip` a una carpeta de trabajo, por ejemplo `D:\Proyectos Sinergia\` (Windows) o `~/sinergia/` (Linux y macOS).
2. Descomprímelo: clic derecho → **Extraer todo** (Windows), doble clic (macOS) o `unzip Kit-Agentes-Sinergia.zip` (Linux). Te queda la carpeta `Kit-Agentes-Sinergia` con esto:
   ```
   Kit-Agentes-Sinergia\
   ├─ INSTALACION.md        ← esta guía
   ├─ LEEME.md              ← qué hace cada agente y cómo se usa
   ├─ agentes\              ← 6 archivos .zip, uno por agente (NO los descomprimas)
   ├─ redmine\              ← herramienta de Redmine
   └─ plantilla_plan_sprints.xlsx     ← Excel del sprint vacío
   ```
3. **No descomprimas** los `.zip` de la carpeta `agentes\`: se suben a Claude tal cual.

---

## Paso 2 · Sube los agentes (skills) a Claude

Cada agente es una *skill* de Claude. Hay dos formas de instalarlos; usa la que te funcione.

### Opción A — Camilo te los comparte (la más rápida)
1. Camilo te comparte las skills desde Claude.
2. En Claude, abre **Plugins** en la barra lateral (o entra a `https://claude.ai/plugins`).
3. Busca la sección **"Compartido contigo"** (*Shared with you*).
4. Las skills compartidas **llegan apagadas**: actívalas una por una (`analista-hu`, `equipo`, `lider`, `manager`, `flujo-hu`, `auditor`, `registro`).

### Opción B — Subirlas tú desde el kit
1. En Claude, abre **Plugins** en la barra lateral (o entra a `https://claude.ai/plugins`).
2. Pulsa **Agregar** (*Add*) → **Subir plugin** (*Upload plugin*). Esta opción también acepta ZIP de skills.
3. Elige `agentes\sinergia-hu.zip` y confirma.
4. Repite con los otros cinco:
   - `sinergia-equipo.zip`
   - `sinergia-lider.zip`
   - `sinergia-flujo.zip`
   - `sinergia-auditor.zip`
   - `sinergia-registro.zip`
5. Revisa que las siete queden **activadas**: **Tus plugins** → **Mostrar todo** → filtro **Skills**.

> **¿No ves "Plugins" ni "Subir plugin"?** Puede que tu organización tenga apagada la opción "Plugins and skills". Pídele a un propietario (*owner*) de la organización en Claude que la active, o que te comparta las skills como en la opción A.

### Opción C — Claude Code (terminal)
Descomprime los siete `.zip` en tu carpeta personal de skills y abre una sesión nueva. Desde la carpeta del kit:

- **Linux y macOS:**
  ```bash
  mkdir -p ~/.claude/skills
  for z in agentes/*.zip; do unzip -o "$z" -d ~/.claude/skills; done
  ```
- **Windows (PowerShell):**
  ```powershell
  Get-ChildItem agentes\*.zip | ForEach-Object { Expand-Archive $_ "$HOME\.claude\skills" -Force }
  ```

### Opción E — Un solo plugin para la terminal y la app de escritorio
Instala los 16 agentes de una vez. El plugin queda en tu cuenta de Claude y lo usan Claude Code y la app de escritorio con esa misma cuenta; no lo combines con la opción C, o verás los agentes duplicados.

1. Desde la carpeta del kit, corre `python3 build.py` (Windows: `python build.py`). Genera la carpeta `dist/claude/skill/` y `dist/claude/plugin-skill.zip`.
2. Súbelo de una de estas formas:
   - En **Plugins** → **Agregar** → **Subir plugin**, elige `plugin-skill.zip`.
   - En Claude Code, pide: "guarda en mi cuenta el plugin de `dist/claude/skill`".
3. Abre una sesión nueva en la terminal y reinicia la app de escritorio.

Para actualizar: sube la versión en `package.json` y repite los pasos. El plugin nuevo reemplaza al anterior.

**`/` o `@` en Claude Code.** El plugin trae cada agente de las dos formas:

| Forma | Ejemplo | Cuándo |
|---|---|---|
| Skill (`/`) | `/skill:sinergia-flujo 78607` | Trabaja en tu conversación y puede preguntarte. Úsala para los flujos con aprobaciones 🔒: `sinergia-manager`, `sinergia-lider`, `sinergia-flujo`, `sinergia-flujo-analista`, `sinergia-hu`, `sinergia-qa-integral`, `sinergia-registro`. Los 4 con **flujo interactivo** (`sinergia-manager`, `sinergia-flujo`, `sinergia-flujo-analista`, `sinergia-qa-integral`) mantienen el flujo agente↔usuario: cada fase de decisión se consulta al usuario y espera respuesta. |
| Subagente (`@`) | escribe `@`, busca `sinergia-hu`, `sinergia-auditor`, `sinergia-dev`… y elígelo en el menú | Trabaja aparte y devuelve un informe. Sirve para tareas cerradas, como `sinergia-auditor`, `sinergia-sec` o `sinergia-qa-plan`. Si necesita una aprobación, se detiene y te la pide en el informe |

Los subagentes llevan el nombre del rol con prefijo `sinergia-` (`sinergia-flujo`, `sinergia-dev`, `sinergia-qa`, `sinergia-uiux`, `sinergia-sec`…); el prefijo ya garantiza los 3+ caracteres que exige claude.ai. `build.py` los genera desde `src/agentes/`; no los edites en `dist/`.

### Comprueba que quedaron
Abre un chat nuevo y escribe `/`. En la lista deben aparecer las siete skills. También puedes buscarlas en **+ → Plugins** dentro del chat.

### Opción D — Otros harness (Codex, OpenCode, Hermes)

Los 7 agentes son carpetas con `SKILL.md` (estándar de skills que las cuatro herramientas entienden).
En la carpeta `dist/` del kit vienen ya listos por plataforma:

| Harness | Dónde va | Cómo se invocan |
|---|---|---|
| **Codex** | `.agents/skills/<agente>/` del repo, o `~/.agents/skills/` (usuario) | `$analista-hu` o `/skills` para verlas. Codex debe ejecutarse dentro de un repo git (p. ej. el de Ale ERP); la carpeta del kit no es un repo |
| **OpenCode** | `.opencode/skills/<agente>/` del proyecto, o `~/.config/opencode/skills/` (global); por compatibilidad también lee `~/.claude/skills` y `~/.agents/skills` | Se anuncian solas; el agente las carga cuando tu mensaje coincide (`@sinergia-hu`, `@sinergia-flujo`…) |
| **Hermes** | Carpeta de skills de Hermes; en Windows: `%LOCALAPPDATA%\hermes\skills\software-development\<agente>\` | Se cargan por relevancia al escribir `@sinergia-hu`, `@sinergia-flujo`, `@sinergia-lider`, etc. |

Copiar desde la carpeta del kit:

**Linux / macOS**
```bash
# Codex (proyecto actual)
mkdir -p .agents/skills && cp -r dist/codex/skills/* .agents/skills/
# OpenCode (proyecto actual)
mkdir -p .opencode/skills && cp -r dist/opencode/skills/* .opencode/skills/
# Hermes (global)
mkdir -p "$HOME/.hermes/skills/software-development" && cp -r dist/hermes/skills/* "$HOME/.hermes/skills/software-development/"
```

**Windows (PowerShell)**
```powershell
# Codex
New-Item -ItemType Directory -Force "$PWD\.agents\skills" | Out-Null
Copy-Item dist\codex\skills\* "$PWD\.agents\skills" -Force
# OpenCode
New-Item -ItemType Directory -Force "$PWD\.opencode\skills" | Out-Null
Copy-Item dist\opencode\skills\* "$PWD\.opencode\skills" -Force
# Hermes
New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\hermes\skills\software-development" | Out-Null
Copy-Item dist\hermes\skills\* "$env:LOCALAPPDATA\hermes\skills\software-development" -Force
```

Notas:
- En Codex (versión ≥0.176) las descripciones se ocultan de la lista por defecto: usa `$nombre` o `/skills` para verlas; si quieres verlas siempre, pon `omit_skill_descriptions = false` en la config.
- Las reglas del equipo y el mapa del ecosistema están en `dist/contexto/`: copia `AGENTS.md` a la raíz del repo (Codex, OpenCode y Hermes lo cargan solos), los cuatro archivos del mapa (`REPOSITORIOS.md` y `repositorios.json` con los 21 proyectos, y `MAPA-ECOSISTEMA.md` y `mapa-ecosistema.json` con arquitectura, alcance, a dónde apuntar, política de selección de repositorios, flujo git y puntos de importancia de la HU por rol) y `CLAUDE.md` si usas Claude Code.
- En Hermes las descripciones ya vienen cortas y con etiquetas (`metadata.hermes.tags`), así el agente las encuentra por relevancia.
- La herramienta `redmine/` no cambia: es Node puro y funciona igual en las cuatro plataformas (pasos 3 a 6 de esta guía).

---

## Paso 3 · Copia la herramienta de Redmine y el Excel

1. Copia la carpeta `redmine` del kit a donde quieras dejarla, por ejemplo `D:\Proyectos Sinergia\redmine` (Windows) o `~/sinergia/redmine` (Linux y macOS).
2. Copia `plantilla_plan_sprints.xlsx` donde quieras tenerlo, por ejemplo al lado de esa carpeta. Puedes cambiarle el nombre.
3. Abre una terminal en tu carpeta `redmine` y deja que el kit revise e instale lo que falte:

   | Sistema | Revisar | Instalar |
   |---|---|---|
   | Linux y macOS | `./preparar.sh` | `./preparar.sh --instalar` |
   | Windows | `.\preparar.cmd` | `.\preparar.cmd -Instalar` |

   Puede pedir tu contraseña de administrador. En macOS necesitas [Homebrew](https://brew.sh).
4. Anota esas dos rutas: el agente te las pedirá la primera vez.

---

## Paso 4 · Crea tu archivo `.env` con la API key de Redmine

La API key es como tu usuario y contraseña de Redmine: **es personal**. Vive solo en el archivo `.env` de tu carpeta `redmine`.

1. **Saca tu clave:**
   1. Entra a `https://redmine.aleerp.com/my/account` (**Mi cuenta**).
   2. En la columna derecha busca **Clave de acceso API** y pulsa **Mostrar**.
   3. Si no aparece ninguna, pulsa **Restablecer** para generarla.
   4. Copia la clave (son 40 caracteres, letras y números).
2. **Crea el `.env`:** abre una terminal en tu carpeta `redmine`, copia la plantilla y ábrela:

   | Sistema | Comandos |
   |---|---|
   | Windows (PowerShell) | `Copy-Item .env.example .env` y luego `notepad .env` |
   | macOS | `cp .env.example .env` y luego `open -e .env` |
   | Linux | `cp .env.example .env` y luego `xdg-open .env` (o `nano .env`) |
3. Reemplaza `pega_aqui_tu_api_key` por tu clave. Debe quedar así, sin comillas ni espacios:
   ```
   REDMINE_API_KEY=0123456789abcdef0123456789abcdef01234567
   ```
   Guarda y cierra.
4. **Prueba la conexión** desde esa misma carpeta:

   | Sistema | Comando |
   |---|---|
   | Linux y macOS | `./redmine.sh yo` |
   | Windows | `.\redmine.cmd yo` |

   Debe mostrar tu nombre de Redmine.

> - Si te saltas el paso 2, el script crea el `.env` la primera vez y te explica qué poner.
> - Si sale **401**, la clave está mal copiada: revisa que no haya espacios ni comillas.
> - En el resto de la guía los comandos van con `./redmine.sh` (Linux y macOS). En Windows usa `.\redmine.cmd` en lugar de `./redmine.sh`, y `-Ejecutar` en lugar de `--ejecutar`.
> - Si Linux o macOS responde "permiso denegado", ejecuta una vez `chmod +x *.sh *.command` en la carpeta `redmine`.
> - En Windows sin Node, `redmine.cmd` usa el PowerShell que ya trae el sistema.
> - **Nunca** pegues la clave en el chat de Claude ni la subas a un repo. El `.gitignore` del kit deja fuera el `.env`.

---

## Paso 4b · Conecta la base de desarrollo (para `@sinergia-manager`, `@sinergia-hu`, `@sinergia-flujo`, `@sinergia-lider` y `@sinergia-dev`)

Hazlo una sola vez, en tu terminal y desde tu carpeta `redmine`. Ten a mano los datos que usas en DBeaver o pgAdmin.

```bash
./bd.sh configurar
```
Te pide servidor, puerto, base, usuario y contraseña (no se ve al escribirla), y prueba la conexión. En Windows: `.\bd.cmd configurar`. Para probarla otro día: `./bd.sh probar`.

> - Pide al responsable de base de datos un usuario **de solo lectura**. El kit bloquea las escrituras, pero ese permiso es la protección de verdad.
> - Si no la configuras, los agentes siguen y te dan las consultas para que las corras tú.

---

## Paso 5 · Ajusta tus datos de Redmine

Abre `IDS-REDMINE.md`, de tu carpeta `redmine`, con VS Code o cualquier editor de texto:

1. En **Tareas fijas**, pon el número de **tu** tarea de "Reuniones y actividades" del sprint actual. Para encontrarla:
   ```bash
   ./redmine.sh mis-tareas
   ```
   Se abre una página con tus tareas abiertas.
2. Cada vez que empiece un sprint, agrega ahí la tarea de reuniones del sprint nuevo.

En el Excel `plantilla_plan_sprints.xlsx`:
1. Borra las filas de ejemplo en las hojas **Plan** y **Bitácora**. Dicen "EJEMPLO".
2. En la hoja **Sprints**, revisa las fechas y las horas por día y agrega los sprints que vienen.

---

## Paso 6 · Conecta tus carpetas en la app de escritorio

> Si usas Claude Code, sáltate este paso: abre la terminal en tu carpeta de trabajo y acepta los permisos cuando los pida.

Sin esto, los agentes no pueden leer tu código ni escribir los documentos de la HU.

1. Abre la **app de escritorio de Claude** e inicia un chat.
2. En el menú **+** del chat, elige **Agregar carpeta** (*Add folder*).
3. Agrega estas carpetas (o una carpeta padre que las contenga a todas):
   - El repo ERP activo: **ERP Internacional** (`aleerp-frontend-international`, versión internacional) o **Ale ERP** (`sinergiaerp-frontend`, proyecto base), por ejemplo `D:\Proyectos Sinergia\Ale Erp\Frontend\aleerp-frontend-international\app`. Consulta `REPOSITORIOS.md` para elegir.
   - La carpeta de Ale HIS, por ejemplo `D:\Proyectos Sinergia\Proyecto His`.
   - Tu carpeta `redmine`.
   - La carpeta donde está tu Excel.
4. Acepta los permisos que pida la app.

---

## Paso 7 · Conecta Figma (solo para `@sinergia-flujo`)

1. En Claude, abre **Plugins** → busca **Figma** → **Conectar**.
2. Inicia sesión con tu cuenta de Figma y autoriza el acceso.
3. Verifica que en Figma puedes abrir el archivo de diseño del proyecto (al menos con permiso de lectura).

> Si no aparece Figma o no te deja conectarlo, pídele a un propietario de la organización que lo habilite. Sin Figma, `@sinergia-flujo` sigue funcionando con capturas de pantalla.

---

## Paso 8 · Primera ejecución: el agente te pide tus rutas

1. En un chat nuevo de la app de escritorio, escribe por ejemplo:
   ```
   @sinergia-hu 78797
   ```
2. La primera vez, el agente te pregunta las rutas que necesita, en un solo mensaje. Los ejemplos son de Windows; en Linux y macOS usa las tuyas, como `/home/ana/sinergia/redmine`:

   | Le dices | Ejemplo |
   |---|---|
   | Carpeta `app` del repo ERP activo (ERP Internacional o Ale ERP, ver `REPOSITORIOS.md`) | `D:\Proyectos Sinergia\Ale Erp\Frontend\aleerp-frontend-international\app` |
   | Carpeta de Ale HIS | `D:\Proyectos Sinergia\Proyecto His` |
   | Carpeta de Redmine | `D:\Proyectos Sinergia\redmine` |
   | Excel del sprint | `D:\Proyectos Sinergia\plantilla_plan_sprints.xlsx` |

3. El agente las guarda en su memoria y en `redmine/config-agentes.md`, y te confirma qué guardó. No te las vuelve a pedir.
4. Si algún día mueves una carpeta, dile por ejemplo: *"mi carpeta de Redmine ahora es E:\trabajo\redmine"*.

---

## Paso 9 · Prueba completa (unos 5 minutos)

1. Descarga una HU tuya de Redmine:
   ```bash
   cd "<tu carpeta redmine>"
   ./redmine.sh leer-hu <número de tu HU>
   ```
   Se crean `hu/<número>.md` y `hu/<número>-listas.sql`. Si la HU tiene bloqueos en Redmine o menciona listas, el script te avisa en amarillo.
2. En Claude: `@sinergia-hu <número de tu HU>`. Debe pasar lo siguiente:
   - Crea el documento `US-<número>-….md` en `docs/epics/` del repo.
   - Propone las tareas y las agrega al Excel con estado "Sin número".
   - Si hay listas, te da las consultas SQL para verificarlas.
3. Si todo eso pasó, el kit está instalado. 🎉

---

## Cómo se usa (resumen)

| Quiero… | Escribo |
|---|---|
| Analizar y planear una HU | `@sinergia-hu 78797` |
| Llevar una HU de Figma a código, con aprobaciones | `@sinergia-flujo 78797` |
| Que el equipo completo trabaje la HU | `@sinergia-lider 78797` |
| Un rol suelto | `@sinergia-dev …`, `@sinergia-qa …`, `@sinergia-uiux …`, `@sinergia-sec …` |
| Revisar cómo va | `@sinergia-auditor sprint 57` |
| Registrar mis horas | `@sinergia-registro hoy 3 h en 78797 análisis` |

Más detalle de cada agente y de los comandos de Redmine: **`LEEME.md`**.

---

## SDK del kit (build, evals, bootstrap)

Desde la raíz del kit (donde está el `package.json`):

```bash
npm run build        # valida esquemas y construye dist/ + zips + reportes
npm run eval         # corre los 8 casos golden contra bd.mjs
npm run test         # build + eval
npm run bootstrap    # preparar.sh --evals: herramientas + build + eval
```

- `npm run bootstrap` es el comando de puesta en marcha completa: instala las herramientas que falten (`preparar.sh --instalar`), construye los artefactos y corre los evals. En Windows usa `.\preparar.cmd` para las herramientas y luego `npm run test`.
- Los resultados quedan en `reports/eval-report.md` y `reports/build-report.md`; la telemetría local en `logs/telemetry.json`.
- Un eval fallido sale con código 1; el de mutación (78797) debe siempre pasar porque valida antes de conectar.

---

## Problemas comunes

| Problema | Solución |
|---|---|
| No veo **Plugins** o **Subir plugin** | La organización tiene apagado "Plugins and skills": pídeselo a un propietario de Claude, o que Camilo te las comparta. |
| Las skills compartidas no se activan solas | Es normal: las compartidas llegan apagadas. Actívalas en Plugins → Compartido contigo. |
| Escribo `@sinergia-hu` y el agente no sabe qué hacer | Revisa que la skill esté activada (Plugins → Tus plugins → Skills). Si sigue igual, abre un chat nuevo. |
| "No encontré tu API key de Redmine" | Falta el `.env` o tiene `pega_aqui_tu_api_key`. Repite el paso 4. |
| Redmine responde **401** | La clave está mal copiada o la restableciste. Cópiala de nuevo en el `.env`. |
| "La ejecución de scripts está deshabilitada" (Windows) | Estás abriendo el `.ps1`. Usa `.\redmine.cmd …`. |
| `node` no se reconoce o no se encuentra | Instala Node LTS desde `https://nodejs.org` y abre una terminal nueva. En Windows, mientras tanto, `.\redmine.cmd …` funciona sin Node. |
| macOS no deja abrir `abrir-panel.command` | Ábrelo desde la terminal: `sh abrir-panel.sh`. |
| "No se pudo conectar" al usar `bd` | El mensaje dice la causa: VPN, servidor o contraseña. Corrige los datos con `./bd.sh configurar`. |
| "No se corrió nada. Hay consultas no permitidas" | `bd` solo lee la estructura y las tablas `prv_listas_*`. Para otra tabla, corre tú la consulta en DBeaver. |
| "No se pudo conectar con…" | Revisa tu conexión o la VPN. Si tu red usa un certificado propio, agrégalo a Node con la variable `NODE_EXTRA_CA_CERTS`. |
| El agente no puede leer mi código | Falta agregar la carpeta en la app de escritorio (paso 6). |
| No puede escribir en el Excel | Ciérralo en Excel y vuelve a pedirlo. Mientras está abierto, el archivo queda bloqueado. |
| `@sinergia-flujo` dice que Figma no está conectado | Haz el paso 7 y abre un chat nuevo. |

---

## Reglas de seguridad (léelas una vez)

- La API key de Redmine solo va en tu `.env`. No la pegues en el chat, no la compartas y no la subas al repo.
- No le pases al chat la contraseña de la base de datos. `@sinergia-flujo` solo consulta la base de **desarrollo**, solo lee y nunca toca datos de pacientes. La contraseña solo se escribe en `./bd.sh configurar`.
- Los agentes **no hacen commit**: tú revisas y subes el código.
- `panel-datos.json` y `config-agentes.md` son personales: no los compartas.
- Para pruebas, usa solo datos inventados, nunca datos reales de pacientes.

Dudas o mejoras: escríbele a Camilo Olea.
