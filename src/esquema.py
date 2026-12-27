"""Validador de esquema para manifiestos y frontmatter (sin dependencias).

Lee `contratos/esquema-manifest.json` y aplica las reglas a mano, porque
`jsonschema` no está instalado en este entorno. Devuelve listas de errores
(strings); el build aborta (exit 1) si hay alguno.
"""
import os
import json
import re

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRATOS = os.path.join(SF, 'contratos')


def cargar_esquema():
    """Carga el esquema de manifiesto desde contratos/esquema-manifest.json."""
    ruta = os.path.join(CONTRATOS, 'esquema-manifest.json')
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def validar_manifest(manifest, agent_name, esquema=None):
    """Valida un manifiesto ya parseado (valores limpios, tags=list).

    Devuelve lista de errores; vacía = válido.
    """
    if esquema is None:
        esquema = cargar_esquema()
    errores = []

    # Claves requeridas
    for clave in esquema.get('requiere', []):
        if clave not in manifest:
            errores.append(f"falta la clave requerida '{clave}'")

    # name: debe coincidir con el directorio y cumplir regex
    if 'name' in manifest:
        nombre = manifest['name']
        if nombre != agent_name:
            errores.append(f"name '{nombre}' no coincide con el directorio '{agent_name}'")
        regex = esquema.get('name', {}).get('regex')
        if regex and not re.match(regex, nombre):
            errores.append(f"name '{nombre}' no cumple el patrón {regex}")

    # trigger: formato @x o @x/@y/@z
    if 'trigger' in manifest:
        t = manifest['trigger']
        regex = esquema.get('trigger', {}).get('regex')
        if regex and not re.match(regex, t):
            errores.append(f"trigger '{t}' no cumple el patrón {regex}")

    # level: 'null' o entero >= mínimo
    if 'level' in manifest:
        lv = str(manifest['level'])
        if lv == 'null':
            pass
        elif re.fullmatch(r'\d+', lv):
            minimo = esquema.get('level', {}).get('min', 0)
            if int(lv) < minimo:
                errores.append(f"level '{lv}' es menor que el mínimo {minimo}")
        else:
            errores.append(f"level '{lv}' debe ser 'null' o un entero >= 0")

    # category: dentro del enum declarado
    if 'category' in manifest:
        cat = manifest['category']
        valores = esquema.get('category', {}).get('valores', [])
        if valores and cat not in valores:
            errores.append(f"category '{cat}' no válida (esperadas: {', '.join(valores)})")

    # role: string no vacío
    if 'role' in manifest:
        role = manifest['role']
        if not (isinstance(role, str) and role.strip()):
            errores.append("role debe ser un string no vacío")

    # tags: lista no vacía de strings no vacíos
    if 'tags' in manifest:
        tags = manifest['tags']
        min_items = esquema.get('tags', {}).get('min_items', 1)
        if not isinstance(tags, list):
            errores.append("tags debe ser una lista")
        elif len(tags) < min_items:
            errores.append(f"tags debe tener al menos {min_items} elemento(s)")
        elif not all(isinstance(t, str) and t.strip() for t in tags):
            errores.append("tags contiene elementos vacíos o que no son string")

    return errores


def validar_frontmatter(fm, agent_name):
    """Valida el frontmatter de SKILL.md (name + description).

    Devuelve lista de errores; vacía = válido.
    """
    errores = []
    if 'name' not in fm:
        errores.append("frontmatter: falta 'name'")
    elif fm['name'] != agent_name:
        errores.append(f"frontmatter: name '{fm['name']}' no coincide con '{agent_name}'")
    if 'description' not in fm:
        errores.append("frontmatter: falta 'description'")
    elif not str(fm['description']).strip():
        errores.append("frontmatter: description vacío")
    return errores
