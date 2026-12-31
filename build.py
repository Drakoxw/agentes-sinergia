#!/usr/bin/env python3
"""
Build script: genera dist/ y agentes/ desde src/agentes/ (fuente única).

Valida los manifiestos contra contratos/esquema-manifest.json (validador a
mano, sin jsonschema), lee la versión semver de package.json raíz, y escribe
telemetría en logs/telemetry.json y reporte en reports/build-report.md.

Uso: python build.py
Exit: 0 si todo validó y construyó; 1 si hay errores de esquema.
"""
import os
import re
import json
import shutil
import zipfile
import sys
import datetime

SF = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SF)
from src.esquema import (validar_manifest, validar_frontmatter, cargar_esquema,
                         cargar_repositorios, validar_repositorios,
                         cargar_mapa_ecosistema, validar_mapa_ecosistema)
from src.telemetria import registrar

SRC = os.path.join(SF, 'src', 'agentes')
DIST = os.path.join(SF, 'dist')
AGENTES = os.path.join(SF, 'agentes')
LOGS = os.path.join(SF, 'logs')
REPORTS = os.path.join(SF, 'reports')

VARIANTS = ['codex', 'opencode', 'hermes']


def cargar_version():
    pkg = os.path.join(SF, 'package.json')
    if os.path.exists(pkg):
        with open(pkg, encoding='utf-8') as f:
            try:
                return json.load(f).get('version', '0.0.0')
            except json.JSONDecodeError:
                return '0.0.0'
    return '0.0.0'


def parse_simple_yaml(text):
    """Parser simple para YAML clave-valor (sin dependencias)."""
    result = {}
    current_key = None
    current_list = []

    for line in text.split('\n'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue

        # Lista de tags
        if line.startswith('tags:'):
            tags_str = line.split(':', 1)[1].strip()
            result['tags'] = json.loads(tags_str)
            continue

        # Clave-valor simple
        match = re.match(r'^(\w+):\s*(.+)$', line)
        if match:
            key, value = match.groups()
            result[key] = value.strip('"')
            current_key = key
            continue

        # Anidación (hierarchy)
        if line.startswith('level:') or line.startswith('role:') or line.startswith('category:'):
            if current_key == 'hierarchy':
                if 'hierarchy' not in result:
                    result['hierarchy'] = {}
                key, value = line.split(':', 1)
                result['hierarchy'][key.strip()] = value.strip().strip('"')

    return result


def parse_frontmatter(content):
    """Extrae frontmatter YAML y cuerpo del SKILL.md."""
    parts = content.split('---')
    if len(parts) < 3:
        return {}, content

    fm_text = parts[1]
    body = '---'.join(parts[2:])

    # Parse frontmatter simple
    fm = {}
    for line in fm_text.split('\n'):
        line = line.strip()
        if not line:
            continue
        match = re.match(r'^(\w+):\s*(.+)$', line)
        if match:
            key, value = match.groups()
            fm[key] = value.strip('"')

    return fm, body


def generate_frontmatter(name, description, tags, variant):
    """Genera frontmatter según variante."""
    fm = f'---\nname: "{name}"\ndescription: "{description}"\n'

    if variant == 'hermes' and tags:
        fm += 'metadata:\n  hermes:\n'
        fm += f'    tags: {json.dumps(tags)}\n'

    fm += '---\n'
    return fm


# Definición de dónde buscar las customizaciones del usuario; se inyecta en el cuerpo
# de cada agente para que todos sepan dónde mirar (carpeta + convención de archivos).
NOTA_CUSTOMIZACIONES = """
## Customizaciones del usuario

El usuario puede tener ajustes o preferencias propias para esta herramienta/agente.
- **Dónde buscar:** la carpeta `customizaciones/` en la raíz del kit (gitignoreada: es local, no se sube al repo).
- **Qué buscar:** archivos cuyo tema coincida con tu tarea (p. ej. `<tema>-redmine.md`, `<acción>.ps1`). Ejemplo real: `@sinergia-registro` usa `customizaciones/metodologia-tiempos-redmine.md`; la herramienta Redmine puede usar `customizaciones/listar-commits.ps1`.
- **Si no hay archivo** para tu tarea, actúa con las reglas por defecto del kit; nunca inventes ajustes.
"""


def inyectar_nota_customizaciones(body):
    """Añade la nota de customizaciones si el cuerpo aún no la menciona."""
    if 'customizaciones' in body.lower():
        return body
    return body.rstrip('\n') + '\n' + NOTA_CUSTOMIZACIONES


def build_agent(agent_name):
    """Construye todas las variantes de un agente."""
    src_dir = os.path.join(SRC, agent_name)
    skill_path = os.path.join(src_dir, 'SKILL.md')
    manifest_path = os.path.join(src_dir, 'manifest.yaml')

    if not os.path.isfile(skill_path):
        print(f'AVISO: {skill_path} no existe, saltando {agent_name}')
        return

    # Leer fuente
    with open(skill_path, encoding='utf-8') as f:
        skill_content = f.read()

    with open(manifest_path, encoding='utf-8') as f:
        manifest = parse_simple_yaml(f.read())

    # Parsear frontmatter y cuerpo
    fm, body = parse_frontmatter(skill_content)
    body = inyectar_nota_customizaciones(body)
    description = fm.get('description', manifest.get('description', ''))
    tags = manifest.get('tags', [])

    # Generar variantes
    for variant in VARIANTS:
        variant_dir = os.path.join(DIST, variant, 'skills', agent_name)
        os.makedirs(variant_dir, exist_ok=True)

        variant_fm = generate_frontmatter(agent_name, description, tags, variant)
        variant_content = variant_fm + body

        variant_skill = os.path.join(variant_dir, 'SKILL.md')
        with open(variant_skill, 'w', encoding='utf-8') as f:
            f.write(variant_content)

        print(f'  ✓ {variant}/{agent_name}/SKILL.md')

    # Generar zips (claude y agentes)
    for zip_dir in [os.path.join(DIST, 'claude'), AGENTES]:
        os.makedirs(zip_dir, exist_ok=True)
        zip_path = os.path.join(zip_dir, f'{agent_name}.zip')

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
            # Usar la variante hermes como fuente para el zip
            hermes_skill = os.path.join(DIST, 'hermes', 'skills', agent_name, 'SKILL.md')
            z.write(hermes_skill, f'{agent_name}/SKILL.md')

        print(f'  ✓ {zip_path} ({os.path.getsize(zip_path)}B)')


# Un subagente de Claude Code no conversa con el usuario: estas reglas van antes del SKILL.md
REGLAS_SUBAGENTE = """# Modo subagente ({trigger})

Te invocaron como subagente de Claude Code con el rol **{trigger}**. {foco}Sigue las instrucciones de abajo con estas reglas, que mandan sobre ellas:
- No ves la conversación previa ni puedes hablar con el usuario: solo recibes el encargo y devuelves un informe final.
- Cuando las instrucciones pidan preguntar, confirmar o esperar una aprobación, **detente ahí**. Devuelve lo avanzado, las preguntas o aprobaciones pendientes y en qué etapa quedaste. Nunca des una aprobación por concedida ni inventes la respuesta.
- Solo cuentan como aprobaciones las que vengan escritas en el encargo.

"""


# claude.ai rechaza el plugin si un subagente tiene menos de 3 caracteres en el nombre.
# Con el prefijo sinergia- todos los roles ya cumplen el mínimo; el chequeo queda por seguridad.
def nombre_subagente(rol):
    """Nombre del subagente de un rol: 'sinergia-qa' -> 'sinergia-qa'."""
    if len(rol) < 3:
        raise ValueError(f"El subagente '{rol}' necesita al menos 3 caracteres")
    return rol


def subagentes_de(trigger):
    """Roles de un trigger: '@sinergia-dev/@sinergia-qa' -> ['sinergia-dev', 'sinergia-qa']."""
    return [t.strip().lstrip('@') for t in trigger.split('/')]


def generar_subagente(rol_sub, trigger, rol, body, interactive=False):
    """Contenido de agents/<nombre_subagente(rol_sub)>.md (formato de subagente de Claude Code)."""
    compartido = len(subagentes_de(trigger)) > 1
    foco = f'Las instrucciones cubren varios roles: actúa solo como @{rol_sub}. ' if compartido else ''
    descripcion = (f'Agente Sinergia @{rol_sub}: {rol}. '
                   'Úsalo solo cuando el usuario lo mencione como subagente con @.')
    if interactive:
        descripcion += (f' Este agente tiene flujo interactivo: para el flujo conversacional con aprobaciones 🔒 usa la skill /skill:{rol_sub}; '
                        'como subagente solo hace trabajo autónomo y se detiene en las preguntas o aprobaciones.')
    return (f'---\nname: {nombre_subagente(rol_sub)}\ndescription: {json.dumps(descripcion, ensure_ascii=False)}\n---\n\n'
            + REGLAS_SUBAGENTE.format(trigger=f'@{rol_sub}', foco=foco)
            + body.lstrip('\n'))


def construir_plugin_claude(agents, version):
    """Genera dist/claude/skill/ (plugin con todos los agentes) y su zip."""
    nombre = 'skill'
    plugin_dir = os.path.join(DIST, 'claude', nombre)
    # Se rehace completo para no arrastrar agentes retirados
    shutil.rmtree(plugin_dir, ignore_errors=True)
    os.makedirs(os.path.join(plugin_dir, '.claude-plugin'))
    os.makedirs(os.path.join(plugin_dir, 'agents'))

    triggers = []
    subagentes = []
    for agent_name in agents:
        with open(os.path.join(SRC, agent_name, 'manifest.yaml'), encoding='utf-8') as f:
            manifest = parse_simple_yaml(f.read())
        trigger = manifest.get('trigger', f'@{agent_name}')
        triggers.append(trigger)
        destino = os.path.join(plugin_dir, 'skills', agent_name)
        os.makedirs(destino)
        # La variante codex solo lleva name y description
        shutil.copyfile(os.path.join(DIST, 'codex', 'skills', agent_name, 'SKILL.md'),
                        os.path.join(destino, 'SKILL.md'))
        # Subagentes: uno por trigger, para que aparezcan en el menú de @
        with open(os.path.join(SRC, agent_name, 'SKILL.md'), encoding='utf-8') as f:
            _, body = parse_frontmatter(f.read())
        body = inyectar_nota_customizaciones(body)
        interactive = str(manifest.get('interactive', 'false')).lower() == 'true'
        for rol_sub in subagentes_de(trigger):
            nombre_sub = nombre_subagente(rol_sub)
            if nombre_sub in subagentes:
                raise ValueError(f'Subagente repetido: {nombre_sub} ({agent_name})')
            subagentes.append(nombre_sub)
            with open(os.path.join(plugin_dir, 'agents', f'{nombre_sub}.md'), 'w', encoding='utf-8') as f:
                f.write(generar_subagente(rol_sub, trigger, manifest.get('role', agent_name), body, interactive))

    with open(os.path.join(plugin_dir, '.claude-plugin', 'plugin.json'), 'w', encoding='utf-8') as f:
        json.dump({'name': nombre, 'version': version,
                   'description': 'Agentes Sinergia: ' + ', '.join(triggers)},
                  f, ensure_ascii=False, indent=2)
        f.write('\n')

    zip_path = os.path.join(DIST, 'claude', f'plugin-{nombre}.zip')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for carpeta, _, archivos in os.walk(plugin_dir):
            for archivo in sorted(archivos):
                ruta = os.path.join(carpeta, archivo)
                z.write(ruta, os.path.relpath(ruta, plugin_dir))
    print(f'✓ {plugin_dir} ({len(agents)} skills, {len(subagentes)} subagentes)')
    print(f'✓ {zip_path}')


def validar_todo():
    """Valida manifiestos + frontmatter de todos los agentes.

    Devuelve lista de (agente, error); vacía = todo válido.
    """
    esquema = cargar_esquema()
    errores = []
    for agent_name in sorted(os.listdir(SRC)):
        agent_dir = os.path.join(SRC, agent_name)
        if not os.path.isdir(agent_dir):
            continue
        manifest_path = os.path.join(agent_dir, 'manifest.yaml')
        skill_path = os.path.join(agent_dir, 'SKILL.md')
        if os.path.isfile(manifest_path):
            with open(manifest_path, encoding='utf-8') as f:
                manifest = parse_simple_yaml(f.read())
            for e in validar_manifest(manifest, agent_name, esquema):
                errores.append((agent_name, e))
        if os.path.isfile(skill_path):
            with open(skill_path, encoding='utf-8') as f:
                fm, _ = parse_frontmatter(f.read())
            for e in validar_frontmatter(fm, agent_name):
                errores.append((agent_name, e))
    return errores


def relacion_str(repo):
    """Describe la relación de un repo con el resto del ecosistema."""
    rel = repo.get('relacion') or {}
    tipo = rel.get('tipo', '')
    if 'repo' in rel:
        return f"{tipo}: `{rel['repo']}`"
    if 'ecosistema' in rel:
        return f"{tipo}: {rel['ecosistema']}"
    return tipo


def url_str(repo):
    """URL del repo o aviso cuando aún no está confirmada."""
    return repo.get('url') or '— (URL por confirmar)'


def tabla_repositorios(catalogo, detallada=False):
    """Tabla markdown del catálogo de repositorios."""
    if detallada:
        lineas = [
            '| Repo | Nombre | Tipo | Ecosistema | Ruta | Stack | Alcance | URL | Relación | Contexto |',
            '|---|---|---|---|---|---|---|---|---|---|'
        ]
        for r in catalogo['repositorios']:
            ctx = f"`{r['contexto']}`" if r.get('contexto') else '— (sin AGENTS.md)'
            lineas.append(
                f"| `{r['id']}` | {r['nombre']} | {r['tipo']} | {r['ecosistema']} | `{r.get('ruta', '')}` | "
                f"{r['stack']} | {', '.join(r.get('alcance', []))} | {url_str(r)} | "
                f"{relacion_str(r)} | {ctx} |"
            )
    else:
        lineas = ['| Repo | Nombre | Tipo | Ecosistema | Alcance |', '|---|---|---|---|---|']
        for r in catalogo['repositorios']:
            lineas.append(
                f"| `{r['id']}` | {r['nombre']} | {r['tipo']} | {r['ecosistema']} | "
                f"{', '.join(r.get('alcance', [])[:4])} |"
            )
    return '\n'.join(lineas) + '\n'


def seccion_repositorios(catalogo, mapa=None):
    """Sección breve de selección de repo para AGENTS.md / CLAUDE.md."""
    texto = (
        '## Repositorios y alcance del ecosistema\n\n'
        'Fuentes de verdad: `contratos/repositorios.json` y `contratos/mapa-ecosistema.json` '
        '(copias portables: `REPOSITORIOS.md`, `repositorios.json`, `MAPA-ECOSISTEMA.md`, '
        '`mapa-ecosistema.json`, generados por `build.py`).\n\n'
        '**Una HU o épica puede necesitar o afectar más de un proyecto/repositorio.** '
        'Antes de actuar, arma el mapa de impacto con `MAPA-ECOSISTEMA.md`: de dónde sale la '
        'funcionalidad (pantalla / prefijo / servicio / tabla) y a dónde apunta en cada capa. '
        '**ERP Internacional** (`aleerp-frontend-international`) es la versión internacional de '
        '**Ale ERP** (`sinergiaerp-frontend`); no los confundas.\n\n'
        + tabla_repositorios(catalogo) + '\n'
        'Confirma el repo de la HU y los repos impactados (si no está claro, pregunta) y lee el '
        '`AGENTS.md` indicado en el catálogo: las reglas de código viven en cada repo, no aquí.\n'
    )
    if mapa:
        pol = mapa.get('politica_seleccion_repos', {})
        legacy = pol.get('legacy_erp', {})
        intl = pol.get('erp_internacional', {})
        texto += '\n### Política de selección de repositorios\n\n'
        texto += f"- **Legacy ERP** ({', '.join('`'+r+'`' for r in legacy.get('repos', []))}): codependientes; **no usar otros proyectos**.\n"
        texto += (f"- **ERP internacional**: `{intl.get('frontend')}` → por defecto `{intl.get('backend_principal')}` "
                  f"y depende de {', '.join('`'+r+'`' for r in intl.get('dependencias', []))}. "
                  "Preguntar si se usa el back por defecto o el repo más especializado; nuevas impresiones/exportables en "
                  f"`{intl.get('impresiones', {}).get('destino')}` (migración progresiva desde `{intl.get('impresiones', {}).get('backend_actual')}`).\n")
        texto += "- Las nuevas HU con alcance HIS pueden usar los demás repositorios del ecosistema.\n"
        texto += '\n### Antes de tocar código (ramas y contratos API)\n\n'
        texto += (f"Actualizar `{mapa['flujo_git']['rama_base']}` y crear una rama nueva desde ella con **prefijo de la épica** "
                  "(los demás desarrolladores crean sus ramas desde ahí). Al generar contratos API (back/full stack), "
                  "preguntar si se crean solo en los backs o también en los fronts respectivos con sus ramas.\n")
        texto += '\n### A dónde apuntar según la funcionalidad\n\n'
        texto += tabla_alcance(mapa) + '\n'
        texto += ('**Info de la HU por rol:** back no necesita diseño ni nombres de archivos del front; '
                  'front no necesita migraciones de BD. Ver `MAPA-ECOSISTEMA.md`.\n')
    return texto


def tabla_alcance(mapa):
    """Tabla de alcance funcional -> repos del mapa de ecosistema."""
    lineas = ['| Funcionalidad | Frontend | Backend principal | Otros / transversales |',
              '|---|---|---|---|']
    for entry in mapa['alcance_funcional']:
        fmt = lambda key: ', '.join(f"`{r}`" for r in entry.get(key, [])) or '—'
        lineas.append(f"| {entry['funcionalidad']} | {fmt('frontend')} | {fmt('backend')} | {fmt('transversales')} |")
    return '\n'.join(lineas) + '\n'


def escribir_contexto_repositorios(contexto_dir, catalogo):
    """Genera REPOSITORIOS.md y repositorios.json en dist/contexto/."""
    md = '# Repositorios del ecosistema Sinergia\n\n'
    md += 'Generado desde `contratos/repositorios.json` por `build.py`.\n\n'
    md += f"URL base: `{catalogo['url_base']}`\n\n"
    md += tabla_repositorios(catalogo, detallada=True)
    md += '\n## Cómo elegir los repos (una HU puede tocar varios)\n\n'
    md += (
        '- **ERP Internacional** (`aleerp-frontend-international`) es la versión internacional del proyecto **Ale ERP** (`sinergiaerp-frontend`). '
        'No son el mismo repo: confirma cuál corresponde a la HU antes de tocar código.\n'
        '- El backend de ERP Internacional es `aleerp-backend-international` (Laravel multi-país, esquemas `public` + `his`).\n'
        '- ALE HIS se compone de un shell (`his-frontend-v2`), microfronts (`his-mf-*`), microservicios (`his-ms-*`), '
        'API de impresión (`his-prints-api`) y soporte (`his-ms-backend-liquibase`, `his-ms-library`).\n'
        '- `url: null` indica que la URL de CodeCommit aún no está confirmada: verifícala en CodeCommit (referencia: `url_base` + `id`).\n'
        '- La columna **Contexto** apunta al `AGENTS.md` del repo elegido: ahí están las reglas de código. '
        'Si no existe (`—`), pide al desarrollador las convenciones o consulta el código y su `README.md`.\n'
        '- `ruta` orienta sobre la ubicación dentro de la raíz del ecosistema; las rutas locales las configura '
        'cada desarrollador en `redmine/config-agentes.md`.\n'
        '- **Legacy ERP** (`sinergiaerp-frontend` + `sinergiaerp-backend-full`) son codependientes: no se mezclan con otros proyectos.\n'
        '- **ERP internacional**: por defecto `aleerp-frontend-international` usa `aleerp-backend-international` y depende de `his-ms-backend-security`; '
        'pregunta siempre si corresponde ese back o un repo más especializado. Nuevas impresiones/exportables en `his-prints-api` '
        '(migración progresiva desde el back internacional).\n'
        '- Para decidir **de dónde y a dónde apuntar**, ramas y contratos API, consulta `MAPA-ECOSISTEMA.md`.\n'
    )
    md_path = os.path.join(contexto_dir, 'REPOSITORIOS.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f'✓ {md_path}')

    json_path = os.path.join(contexto_dir, 'repositorios.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'✓ {json_path}')
    return md_path


def escribir_contexto_mapa(contexto_dir, mapa):
    """Genera MAPA-ECOSISTEMA.md y mapa-ecosistema.json en dist/contexto/."""
    md = '# Mapa del ecosistema Sinergia (arquitectura y alcance)\n\n'
    md += 'Generado desde `contratos/mapa-ecosistema.json` (fuente: `CONTEXTO-HIS.md`) por `build.py`.\n\n'
    md += f"**Multi-repo:** {mapa['principio_multi_repo']}\n\n"
    md += f"Raíz de proyectos (referencia): `{mapa['raiz_proyectos']}`\n\n"

    md += '## Arquitectura\n\n```\nNavegador\n'
    md += f"  └─ {mapa['arquitectura']['shell']} (shell Angular)\n"
    for i, mf in enumerate(mapa['arquitectura']['microfronts']):
        ramas = ['├─' if i < len(mapa['arquitectura']['microfronts']) - 1 else '└─']
        md += f"       {ramas[0]} {mf}   (remoto Native Federation)\n"
    md += '            │  HTTP\n            ▼\n'
    md += f"       {mapa['arquitectura']['enrutador']}\n            ▼\n"
    md += f"       {mapa['arquitectura']['backend']}\n"
    for dato in mapa['arquitectura']['datos']:
        md += f"            ├─ {dato}\n"
    md += '```\n\n'
    md += f"- Frontend ERP independiente: `{mapa['arquitectura']['frontend_independiente']}` — {mapa['arquitectura']['frontend_independiente_nota']}\n"
    if mapa['arquitectura'].get('erp_base'):
        md += f"- ERP base: `{mapa['arquitectura']['erp_base']}` — {mapa['arquitectura'].get('erp_base_nota', '')}\n"
    md += f"- Backend ERP: `{mapa['arquitectura']['backend_erp']}` — {mapa['arquitectura']['backend_erp_nota']}\n\n"

    md += '## Capas y estructura\n\n'
    for k, v in mapa['capas'].items():
        md += f'- **{k}**: {v}\n'
    md += '\n'
    for k, v in mapa['estructura_repos'].items():
        md += f'- **{k}**: {v}\n'
    md += '\n'

    pol = mapa['politica_seleccion_repos']
    legacy = pol['legacy_erp']
    intl = pol['erp_internacional']
    imp = intl['impresiones']
    md += '## Política de selección de repositorios\n\n'
    md += '### ERP legacy (cerrado)\n\n'
    md += (f"- Repos codependientes: {', '.join('`'+r+'`' for r in legacy['repos'])}.\n"
           f"- {legacy['regla']}\n"
           f"- {legacy['si_la_hu_pide_algo_de_otros_proyectos']}\n\n")
    md += '### ERP internacional\n\n'
    md += (f"- Frontend: `{intl['frontend']}`. Backend principal por defecto: `{intl['backend_principal']}`.\n"
           f"- Dependencias: {', '.join('`'+r+'`' for r in intl['dependencias'])}.\n"
           f"- Impresiones: hoy en `{imp['backend_actual']}`; nuevas en `{imp['destino']}`; {imp['migracion']}\n"
           f"- **Pregunta obligatoria:** {intl['regla_seleccion_backend']}\n"
           f"- {intl['nuevas_hu_con_his']}\n\n")

    flujo = mapa['flujo_git']
    md += '## Flujo git antes de tocar código\n\n'
    md += f"**Aplica a:** {flujo['aplica_a']}\n\n"
    for paso in flujo['pasos']:
        md += f'- {paso}\n'
    md += f"\n**Contratos API:** {flujo['contratos_api']}\n\n"

    md += '## Información de la HU según el rol\n\n'
    md += '| Rol | Necesita de la HU | NO necesita |\n|---|---|---|\n'
    for rol, info in mapa['informacion_por_rol'].items():
        md += f"| **{rol}** | {', '.join(info['necesita'])} | {', '.join(info['no_necesita']) or '—'} |\n"
    md += '\n'

    md += '## A dónde apuntar según la funcionalidad\n\n'
    md += ('Guía inicial: confirma en el código qué API consume cada pantalla. '
           'Esta tabla no sustituye el mapa de impacto de la HU.\n\n')
    md += tabla_alcance(mapa) + '\n'
    for entry in mapa['alcance_funcional']:
        if entry.get('nota'):
            md += f"- **{entry['funcionalidad']}**: {entry['nota']}\n"
    md += '\n'

    md += '## Puertos y prefijos\n\n'
    md += '| Repo | Puerto | Prefijo | Nota |\n|---|---|---|---|\n'
    for f in mapa['puertos_y_prefijos']:
        md += f"| `{f['repo']}` | {f.get('puerto', '—')} | {f.get('prefijo') or '—'} | {f.get('nota', '')} |\n"
    md += '\n'

    md += '## Comunicación por RabbitMQ\n\n'
    md += '| Origen | Destino | Cola | Para qué |\n|---|---|---|---|\n'
    for c in mapa['rabbitmq']:
        destino = f"`{c['destino']}`" if c.get('destino') else 'Consumidor no localizado'
        md += f"| `{c['origen']}` | {destino} | `{c['cola']}` | {c['para_que']} |\n"
    md += '\n'

    md += '## Dónde buscar en el código\n\n'
    for k, v in mapa['rutas_clave'].items():
        md += f'- **{k}**: `{v}`\n'
    md += '\n'

    md += '## Reglas para el agente\n\n'
    for i, regla in enumerate(mapa['reglas_agente'], 1):
        md += f'{i}. {regla}\n'
    md += '\n'

    md += '## Carpetas a ignorar\n\n'
    for carpeta in mapa['carpetas_ignorar']:
        md += f'- `{carpeta}`\n'
    md += '\n'

    md += '## Puntos sin confirmar\n\n'
    for punto in mapa['puntos_sin_confirmar']:
        md += f'- {punto}\n'

    md_path = os.path.join(contexto_dir, 'MAPA-ECOSISTEMA.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f'✓ {md_path}')

    json_path = os.path.join(contexto_dir, 'mapa-ecosistema.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(mapa, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'✓ {json_path}')
    return md_path


CHANGELOG_PATH = os.path.join(SF, 'CHANGELOG.md')
VERSION_STATE = os.path.join(LOGS, 'version-state.json')


def leer_version_anterior():
    """Última versión informada por un build previo (logs/version-state.json)."""
    if os.path.isfile(VERSION_STATE):
        try:
            with open(VERSION_STATE, encoding='utf-8') as f:
                return json.load(f).get('version')
        except (json.JSONDecodeError, OSError):
            return None
    return None


def escribir_version(version):
    os.makedirs(LOGS, exist_ok=True)
    with open(VERSION_STATE, 'w', encoding='utf-8') as f:
        json.dump({'version': version}, f, ensure_ascii=False, indent=2)


def entrada_changelog(version):
    """Líneas de CHANGELOG.md para la versión (entre '## [version]' y el siguiente '## ')."""
    if not os.path.isfile(CHANGELOG_PATH):
        return []
    with open(CHANGELOG_PATH, encoding='utf-8') as f:
        lineas = f.readlines()
    inicio = None
    for i, l in enumerate(lineas):
        if l.startswith(f'## [{version}]'):
            inicio = i + 1
            break
    if inicio is None:
        return []
    out = []
    for l in lineas[inicio:]:
        if l.startswith('## '):
            break
        out.append(l.rstrip('\n'))
    return out


def reportar_cambios(version):
    """Si la versión cambió respecto al último build informado, muestra el CHANGELOG."""
    anterior = leer_version_anterior()
    if anterior is None:
        escribir_version(version)
        return
    if anterior == version:
        return
    print()
    print(f'⚠ Actualización de versión: {anterior} → {version}')
    print('Cambios (CHANGELOG.md):')
    for l in entrada_changelog(version):
        print(f'  {l}')
    print(f'Versión anterior informada: {anterior}. Detalle completo en CHANGELOG.md.')
    escribir_version(version)


def listar_agentes_por_arnes(hierarchy):
    """Lista cada agente y cómo ejecutarlo en cada arnés."""
    print()
    print('=== Agentes y cómo ejecutarlos en cada arnés ===')
    for h in hierarchy:
        name = h['name']
        trigger = h['trigger']
        roles = subagentes_de(trigger)
        sub = ' '.join('@' + r for r in roles)
        interactive = str(h.get('interactive', 'false')).lower() == 'true'
        print(f'• {name}  ({trigger})')
        print(f'    Claude:  /skill:{name}   |   subagente @: {sub}')
        print(f'    Codex:   ${name}   o   /skills')
        print(f'    OpenCode/Hermes:  escribe {trigger}   (auto-carga por relevancia)')
        if interactive:
            print(f'    ⚠ Flujo interactivo: usa la skill (/skill:{name}) para el flujo conversacional con aprobaciones 🔒; el subagente @ solo para trabajo autónomo (se detiene en las preguntas).')
    print()


def main():
    print('=== Build SDK Sinergia ===')
    version = cargar_version()
    print(f'Versión: {version}')
    print(f'Fuente: {SRC}')
    print(f'Dist: {DIST}')
    print()

    # Validar esquemas, catálogo de repositorios y mapa de ecosistema antes de construir
    errores = validar_todo()
    catalogo = cargar_repositorios()
    mapa = cargar_mapa_ecosistema()
    for e in validar_repositorios(catalogo):
        errores.append(('repositorios.json', e))
    for e in validar_mapa_ecosistema(mapa, catalogo):
        errores.append(('mapa-ecosistema.json', e))
    if errores:
        print('ERRORES de esquema:')
        for agente, e in errores:
            print(f'  [{agente}] {e}')
        registrar('build', {'version': version, 'estado': 'fallido', 'errores': len(errores)})
        sys.exit(1)

    # Limpieza de salidas previas (dist/ y agentes/): evita arrastrar zips/carpetas
    # de nombres viejos (prefijos pendientes). Todo se regenera más abajo.
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.rmtree(AGENTES, ignore_errors=True)
    os.makedirs(DIST, exist_ok=True)
    print('✓ Limpieza previa de dist/ y agentes/')

    agents = [a for a in sorted(os.listdir(SRC)) if os.path.isdir(os.path.join(SRC, a))]
    print(f'✓ Esquemas validados ({len(agents)} agentes, {len(catalogo["repositorios"])} repositorios, '
          f'{len(mapa["alcance_funcional"])} áreas funcionales)')
    print()

    # Construir todos los agentes
    for agent_name in agents:
        print(f'Construyendo {agent_name}:')
        build_agent(agent_name)
        print()

    # Plugin de Claude (terminal y escritorio)
    construir_plugin_claude(agents, version)

    # Generar contexto (AGENTS.md, CLAUDE.md)
    contexto_dir = os.path.join(DIST, 'contexto')
    os.makedirs(contexto_dir, exist_ok=True)

    # Leer jerarquía de manifiestos (estructura plana)
    hierarchy = []
    for agent_name in agents:
        manifest_path = os.path.join(SRC, agent_name, 'manifest.yaml')
        if os.path.isfile(manifest_path):
            with open(manifest_path, encoding='utf-8') as f:
                manifest = parse_simple_yaml(f.read())
            hierarchy.append({
                'name': agent_name,
                'trigger': manifest.get('trigger', f'@{agent_name}'),
                'level': manifest.get('level', 'null'),
                'role': manifest.get('role', ''),
                'category': manifest.get('category', ''),
                'interactive': manifest.get('interactive', 'false'),
            })

    # Ordenar por nivel (manager=0, lider=1, equipo=2, luego transversales)
    def level_key(x):
        if x['level'] == 'null':
            return (1, 999)
        return (0, int(x['level']))
    hierarchy.sort(key=level_key)

    # Generar AGENTS.md
    agents_md = '# Agentes del kit Sinergia\n\n'
    agents_md += '## Jerarquía\n\n'
    for h in hierarchy:
        level_str = f"Nivel {h['level']}" if h['level'] != 'null' else 'Transversal'
        agents_md += f"- **{h['name']}** ({h['trigger']}) — {h['role']} [{level_str}]\n"

    agents_md += '\n## Orden de coordinación\n\n'
    agents_md += '1. **@sinergia-manager** (orquestrador): mapea y valida la épica, coordina al resto.\n'
    agents_md += '2. **@sinergia-lider** (management): ejecuta el flujo fase por fase sobre una HU.\n'
    agents_md += '3. **@sinergia-equipo** (execution): @sinergia-dev/@sinergia-qa/@sinergia-uiux/@sinergia-sec ejecutan tareas.\n'
    agents_md += '4. **Transversales**: @sinergia-hu/@sinergia-flujo (análisis), @sinergia-auditor (calidad), @sinergia-registro (soporte).\n\n'
    agents_md += '## Agentes con flujo interactivo (skill conversacional)\n\n'
    agents_md += ('Estos agentes coordinan con **aprobaciones 🔒** y mantienen el flujo entre agente y usuario. Su forma primaria es la **skill** '
                  '(`/skill:<name>` o escribir `@<trigger>`): cada fase de decisión se consulta al usuario y espera respuesta. El **subagente** '
                  '(`@` menú) solo sirve para trabajo autónomo/cerrado; si necesita una aprobación, se detiene y la devuelve en el informe.\n\n'
                  '- `sinergia-manager`: coordina la épica con aprobación del desarrollador.\n'
                  '- `sinergia-flujo`: 8 etapas con aprobaciones explícitas (🔒).\n'
                  '- `sinergia-flujo-analista`: 3 fases con aprobación humana (líder de análisis, PO, líder de QA).\n'
                  '- `sinergia-qa-integral`: visto bueno/bloqueo de deploy; pregunta dónde guardar la evidencia.\n\n')
    agents_md += '## Customizaciones del usuario\n\n'
    agents_md += ('El usuario puede mantener ajustes/preferencias en `customizaciones/` (raíz del kit, **gitignoreado**, local). '
                  '**Cada agente/herramienta debe revisarlo** antes de actuar y aplicar los ajustes que correspondan a su tarea '
                  '(p. ej. `@sinergia-registro` usa `metodologia-tiempos-redmine.md`; la herramienta Redmine puede usar `listar-commits.ps1`). '
                  'Si no hay ajuste para la tarea, usa las reglas por defecto (nunca inventes ajustes).\n\n')
    agents_md += seccion_repositorios(catalogo, mapa)

    agents_md_path = os.path.join(contexto_dir, 'AGENTS.md')
    with open(agents_md_path, 'w', encoding='utf-8') as f:
        f.write(agents_md)
    print(f'✓ {agents_md_path}')

    # Generar CLAUDE.md (similar a AGENTS.md)
    claude_md = agents_md.replace('# Agentes del kit Sinergia', '# Contexto para Claude Code')
    claude_md_path = os.path.join(contexto_dir, 'CLAUDE.md')
    with open(claude_md_path, 'w', encoding='utf-8') as f:
        f.write(claude_md)
    print(f'✓ {claude_md_path}')

    # Contexto portable de repositorios y mapa de ecosistema
    escribir_contexto_repositorios(contexto_dir, catalogo)
    escribir_contexto_mapa(contexto_dir, mapa)

    # Telemetría + reporte de build
    registrar('build', {'version': version, 'estado': 'ok',
                        'agentes': len(agents), 'variantes': len(VARIANTS),
                        'repositorios': len(catalogo['repositorios']),
                        'areas_funcionales': len(mapa['alcance_funcional'])})
    os.makedirs(REPORTS, exist_ok=True)
    lineas = ['# Reporte de build\n\n']
    lineas.append(f'Fecha: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
    lineas.append(f'Versión: {version}\n')
    lineas.append(f'Agentes: {len(agents)}\n')
    lineas.append(f'Repositorios: {len(catalogo["repositorios"])}\n')
    lineas.append(f'Áreas funcionales mapeadas: {len(mapa["alcance_funcional"])}\n')
    lineas.append(f'Variantes: {", ".join(VARIANTS)}\n\n')
    lineas.append('| Agente | Nivel | Trigger | Rol |\n|---|---|---|---|\n')
    for h in hierarchy:
        nivel = 'Transversal' if h['level'] == 'null' else f"Nivel {h['level']}"
        lineas.append(f"| {h['name']} | {nivel} | {h['trigger']} | {h['role']} |\n")
    lineas.append('\n## Cómo ejecutar cada agente\n\n')
    for h in hierarchy:
        roles = subagentes_de(h['trigger'])
        sub = ' '.join('@' + r for r in roles)
        interactive = str(h.get('interactive', 'false')).lower() == 'true'
        marca = ' ⚠ **flujo interactivo**: usa la skill para el flujo conversacional con aprobaciones 🔒; el subagente solo para trabajo autónomo (se detiene en las preguntas).' if interactive else ''
        lineas.append(f"- **{h['name']}** ({h['trigger']}): Claude `/skill:{h['name']}` o subagente `@{sub}`; Codex `${h['name']}` o `/skills`; OpenCode/Hermes `{h['trigger']}` (auto-carga por relevancia).{marca}\n")
    with open(os.path.join(REPORTS, 'build-report.md'), 'w', encoding='utf-8') as f:
        f.writelines(lineas)
    print('✓ logs/telemetry.json')
    print('✓ reports/build-report.md')

    reportar_cambios(version)
    listar_agentes_por_arnes(hierarchy)

    print('\n=== Build completado ===')


if __name__ == '__main__':
    main()
