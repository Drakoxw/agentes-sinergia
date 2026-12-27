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
import zipfile
import sys
import datetime

SF = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SF)
from src.esquema import validar_manifest, validar_frontmatter, cargar_esquema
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


def main():
    print('=== Build SDK Sinergia ===')
    version = cargar_version()
    print(f'Versión: {version}')
    print(f'Fuente: {SRC}')
    print(f'Dist: {DIST}')
    print()

    # Validar esquemas antes de construir
    errores = validar_todo()
    if errores:
        print('ERRORES de esquema:')
        for agente, e in errores:
            print(f'  [{agente}] {e}')
        registrar('build', {'version': version, 'estado': 'fallido', 'errores': len(errores)})
        sys.exit(1)

    agents = [a for a in sorted(os.listdir(SRC)) if os.path.isdir(os.path.join(SRC, a))]
    print(f'✓ Esquemas validados ({len(agents)} agentes)')
    print()

    # Construir todos los agentes
    for agent_name in agents:
        print(f'Construyendo {agent_name}:')
        build_agent(agent_name)
        print()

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
    agents_md += '1. **@manager** (orquestrador): mapea y valida la épica, coordina al resto.\n'
    agents_md += '2. **@lider** (management): ejecuta el flujo fase por fase sobre una HU.\n'
    agents_md += '3. **@equipo** (execution): @dev/@qa/@uiux/@sec ejecutan tareas.\n'
    agents_md += '4. **Transversales**: @hu/@flujo (análisis), @auditor (calidad), @registro (soporte).\n'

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

    # Telemetría + reporte de build
    registrar('build', {'version': version, 'estado': 'ok',
                        'agentes': len(agents), 'variantes': len(VARIANTS)})
    os.makedirs(REPORTS, exist_ok=True)
    lineas = ['# Reporte de build\n\n']
    lineas.append(f'Fecha: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
    lineas.append(f'Versión: {version}\n')
    lineas.append(f'Agentes: {len(agents)}\n')
    lineas.append(f'Variantes: {", ".join(VARIANTS)}\n\n')
    lineas.append('| Agente | Nivel | Trigger | Rol |\n|---|---|---|---|\n')
    for h in hierarchy:
        nivel = 'Transversal' if h['level'] == 'null' else f"Nivel {h['level']}"
        lineas.append(f"| {h['name']} | {nivel} | {h['trigger']} | {h['role']} |\n")
    with open(os.path.join(REPORTS, 'build-report.md'), 'w', encoding='utf-8') as f:
        f.writelines(lineas)
    print('✓ logs/telemetry.json')
    print('✓ reports/build-report.md')

    print('\n=== Build completado ===')


if __name__ == '__main__':
    main()
