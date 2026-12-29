"""Validador de esquema para manifiestos, frontmatter, catálogo de repos y mapa de ecosistema (sin dependencias).

Lee los esquemas de `contratos/` y aplica las reglas a mano, porque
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


def cargar_esquema_repositorios():
    """Carga el esquema del catálogo de repositorios."""
    ruta = os.path.join(CONTRATOS, 'esquema-repositorios.json')
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def cargar_repositorios():
    """Carga el catálogo de repositorios desde contratos/repositorios.json."""
    ruta = os.path.join(CONTRATOS, 'repositorios.json')
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def cargar_mapa_ecosistema():
    """Carga el mapa de arquitectura y alcance desde contratos/mapa-ecosistema.json."""
    ruta = os.path.join(CONTRATOS, 'mapa-ecosistema.json')
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def validar_repositorios(catalogo, esquema=None):
    """Valida el catálogo de repositorios.

    Devuelve lista de errores; vacía = válido.
    """
    if esquema is None:
        esquema = cargar_esquema_repositorios()
    errores = []

    for clave in esquema.get('requiere', []):
        if clave not in catalogo:
            errores.append(f"catálogo: falta la clave requerida '{clave}'")
    if 'url_base' in catalogo and not str(catalogo['url_base']).startswith('https://'):
        errores.append("catálogo: url_base debe empezar por https://")

    repos = catalogo.get('repositorios')
    if not isinstance(repos, list) or not repos:
        errores.append("catálogo: 'repositorios' debe ser una lista no vacía")
        return errores

    todos_ids = {r.get('id') for r in repos if isinstance(r, dict)}
    ids = set()
    urls = set()
    for repo in repos:
        if not isinstance(repo, dict):
            errores.append("catálogo: cada repositorio debe ser un objeto")
            continue
        rid = repo.get('id', '?')
        for clave in esquema.get('repo_requiere', []):
            if clave not in repo:
                errores.append(f"[{rid}] falta la clave requerida '{clave}'")

        id_reg = esquema.get('id', {}).get('regex')
        if isinstance(repo.get('id'), str) and id_reg and not re.match(id_reg, repo['id']):
            errores.append(f"[{rid}] id no cumple el patrón {id_reg}")
        if rid in ids:
            errores.append(f"[{rid}] id duplicado")
        ids.add(rid)

        url = repo.get('url')
        url_reg = esquema.get('url', {}).get('regex')
        if url is not None:
            if not isinstance(url, str) or (url_reg and not re.match(url_reg, url)):
                errores.append(f"[{rid}] url debe ser null o una URL https://")
            elif url in urls:
                errores.append(f"[{rid}] url duplicada")
            urls.add(url)

        for clave in ('tipo', 'ecosistema', 'raiz_codigo'):
            regla = esquema.get(clave, {})
            if regla.get('tipo') == 'enum' and clave in repo and repo[clave] not in regla.get('valores', []):
                errores.append(f"[{rid}] {clave} '{repo.get(clave)}' no válida")

        for clave in ('nombre', 'stack', 'descripcion'):
            if not (isinstance(repo.get(clave), str) and repo[clave].strip()):
                errores.append(f"[{rid}] {clave} debe ser un string no vacío")

        for clave in ('ruta', 'ruta_local', 'prefijo'):
            regla = esquema.get(clave, {})
            valor = repo.get(clave)
            if valor is not None:
                if not isinstance(valor, str) or (regla.get('regex') and not re.match(regla['regex'], valor)):
                    errores.append(f"[{rid}] {clave} no cumple el patrón {regla.get('regex')}")
                elif clave in ('ruta', 'ruta_local') and rid != valor.split('/')[-1]:
                    errores.append(f"[{rid}] {clave} debe terminar en el id del repo")

        puerto = repo.get('puerto')
        if puerto is not None and (not isinstance(puerto, int) or isinstance(puerto, bool) or puerto <= 0):
            errores.append(f"[{rid}] puerto debe ser un entero positivo")

        alcance = repo.get('alcance')
        if not (isinstance(alcance, list) and alcance and all(isinstance(a, str) and a.strip() for a in alcance)):
            errores.append(f"[{rid}] alcance debe ser una lista no vacía de strings")

        ctx = repo.get('contexto')
        ctx_reg = esquema.get('contexto', {}).get('regex')
        if ctx is not None:
            if not isinstance(ctx, str) or (ctx_reg and not re.match(ctx_reg, ctx)):
                errores.append(f"[{rid}] contexto debe ser null o una ruta .../AGENTS.md")

        rel = repo.get('relacion')
        if not isinstance(rel, dict):
            errores.append(f"[{rid}] relacion debe ser un objeto")
        else:
            tipos = esquema.get('relacion_tipo', {}).get('valores', [])
            if rel.get('tipo') not in tipos:
                errores.append(f"[{rid}] relacion.tipo '{rel.get('tipo')}' no válida")
            if 'repo' in rel and rel['repo'] not in todos_ids:
                errores.append(f"[{rid}] relacion.repo '{rel['repo']}' no existe en el catálogo")
            if 'ecosistema' in rel and rel['ecosistema'] not in esquema.get('ecosistema', {}).get('valores', []):
                errores.append(f"[{rid}] relacion.ecosistema '{rel['ecosistema']}' no válido")

    return errores


MAPA_REQUIERE = [
    'fuente', 'raiz_proyectos', 'nota', 'principio_multi_repo', 'arquitectura',
    'capas', 'estructura_repos', 'puertos_y_prefijos', 'rabbitmq', 'rutas_clave',
    'politica_seleccion_repos', 'flujo_git', 'informacion_por_rol',
    'alcance_funcional', 'reglas_agente', 'carpetas_ignorar', 'puntos_sin_confirmar'
]


def validar_mapa_ecosistema(mapa, catalogo):
    """Valida el mapa de ecosistema contra el catálogo de repositorios.

    Devuelve lista de errores; vacía = válido.
    """
    errores = []
    ids = {r.get('id') for r in catalogo.get('repositorios', []) if isinstance(r, dict)}

    for clave in MAPA_REQUIERE:
        if clave not in mapa:
            errores.append(f"mapa: falta la clave requerida '{clave}'")

    def check_id(valor, donde):
        if valor is not None and valor not in ids:
            errores.append(f"mapa: {donde} referencia el repo inexistente '{valor}'")

    arq = mapa.get('arquitectura')
    if isinstance(arq, dict):
        check_id(arq.get('shell'), 'arquitectura.shell')
        check_id(arq.get('frontend_independiente'), 'arquitectura.frontend_independiente')
        check_id(arq.get('erp_base'), 'arquitectura.erp_base')
        check_id(arq.get('backend_erp'), 'arquitectura.backend_erp')
        for mid in arq.get('microfronts', []):
            check_id(mid, 'arquitectura.microfronts')
    else:
        errores.append("mapa: 'arquitectura' debe ser un objeto")

    for i, fila in enumerate(mapa.get('puertos_y_prefijos', [])):
        if not isinstance(fila, dict):
            errores.append(f"mapa: puertos_y_prefijos[{i}] debe ser un objeto")
            continue
        check_id(fila.get('repo'), f"puertos_y_prefijos[{i}].repo")
        if fila.get('prefijo') is not None and not str(fila['prefijo']).startswith('/'):
            errores.append(f"mapa: puertos_y_prefijos[{i}].prefijo debe empezar por /")

    for i, cola in enumerate(mapa.get('rabbitmq', [])):
        if not isinstance(cola, dict):
            errores.append(f"mapa: rabbitmq[{i}] debe ser un objeto")
            continue
        check_id(cola.get('origen'), f"rabbitmq[{i}].origen")
        check_id(cola.get('destino'), f"rabbitmq[{i}].destino")
        if not (isinstance(cola.get('cola'), str) and cola['cola'].strip()):
            errores.append(f"mapa: rabbitmq[{i}].cola debe ser un string no vacío")

    pol = mapa.get('politica_seleccion_repos')
    if not isinstance(pol, dict):
        errores.append("mapa: 'politica_seleccion_repos' debe ser un objeto")
    else:
        legacy = pol.get('legacy_erp', {})
        if not (isinstance(legacy, dict) and len(legacy.get('repos', [])) == 2):
            errores.append("mapa: politica_seleccion_repos.legacy_erp.repos debe listar los 2 repos legacy")
        for rid in legacy.get('repos', []):
            check_id(rid, 'politica_seleccion_repos.legacy_erp.repos')
        intl = pol.get('erp_internacional', {})
        if isinstance(intl, dict):
            check_id(intl.get('frontend'), 'politica_seleccion_repos.erp_internacional.frontend')
            check_id(intl.get('backend_principal'), 'politica_seleccion_repos.erp_internacional.backend_principal')
            for rid in intl.get('dependencias', []):
                check_id(rid, 'politica_seleccion_repos.erp_internacional.dependencias')
            imp = intl.get('impresiones', {})
            if isinstance(imp, dict):
                check_id(imp.get('backend_actual'), 'politica_seleccion_repos.erp_internacional.impresiones.backend_actual')
                check_id(imp.get('destino'), 'politica_seleccion_repos.erp_internacional.impresiones.destino')
            else:
                errores.append("mapa: politica_seleccion_repos.erp_internacional.impresiones debe ser un objeto")
        else:
            errores.append("mapa: politica_seleccion_repos.erp_internacional debe ser un objeto")

    flujo = mapa.get('flujo_git')
    if not (isinstance(flujo, dict) and flujo.get('rama_base') == 'develop' and flujo.get('contratos_api')):
        errores.append("mapa: flujo_git debe indicar rama_base 'develop' y política de contratos_api")

    roles = mapa.get('informacion_por_rol')
    if not (isinstance(roles, dict) and roles):
        errores.append("mapa: 'informacion_por_rol' debe ser un objeto no vacío")
    else:
        for rol, info in roles.items():
            if not (isinstance(info, dict) and isinstance(info.get('necesita'), list) and isinstance(info.get('no_necesita'), list)):
                errores.append(f"mapa: informacion_por_rol.{rol} debe tener 'necesita' y 'no_necesita'")

    alcance = mapa.get('alcance_funcional')
    if not isinstance(alcance, list) or not alcance:
        errores.append("mapa: 'alcance_funcional' debe ser una lista no vacía")
    else:
        for i, entry in enumerate(alcance):
            if not isinstance(entry, dict):
                errores.append(f"mapa: alcance_funcional[{i}] debe ser un objeto")
                continue
            if not (isinstance(entry.get('funcionalidad'), str) and entry['funcionalidad'].strip()):
                errores.append(f"mapa: alcance_funcional[{i}].funcionalidad debe ser un string no vacío")
            total = 0
            for capa in ('frontend', 'backend', 'transversales'):
                for rid in entry.get(capa, []):
                    check_id(rid, f"alcance_funcional[{i}].{capa}")
                    total += 1
            if total == 0:
                errores.append(f"mapa: alcance_funcional[{i}] no referencia ningún repo")

    for clave in ('reglas_agente', 'carpetas_ignorar', 'puntos_sin_confirmar'):
        valor = mapa.get(clave)
        if not (isinstance(valor, list) and valor and all(isinstance(v, str) and v.strip() for v in valor)):
            errores.append(f"mapa: '{clave}' debe ser una lista no vacía de strings")

    return errores
