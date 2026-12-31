#!/usr/bin/env python3
"""Tests unitarios del catálogo de repositorios, mapa de ecosistema y su generación en build.py."""
import os
import sys
import copy
import glob

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SF)

from src.esquema import (cargar_repositorios, cargar_esquema_repositorios,
                         validar_repositorios, cargar_mapa_ecosistema,
                         validar_mapa_ecosistema)
from build import tabla_repositorios, tabla_alcance, seccion_repositorios

CATALOGO = cargar_repositorios()
ESQUEMA = cargar_esquema_repositorios()
MAPA = cargar_mapa_ecosistema()


def test_catalogo_valido():
    """El catálogo versionado debe pasar la validación."""
    assert validar_repositorios(CATALOGO, ESQUEMA) == []


def test_mapa_valido():
    """El mapa de ecosistema debe pasar la validación contra el catálogo."""
    assert validar_mapa_ecosistema(MAPA, CATALOGO) == []


def test_catalogo_tiene_todo_el_ecosistema():
    """Los 22 proyectos del catálogo (20 de CONTEXTO-HIS.md + sinergiaerp-backend-full legacy + sinergiaerp-backend-seed-qa seeders)
    y la relación ERP Internacional / Ale ERP."""
    repos = {r['id']: r for r in CATALOGO['repositorios']}
    assert len(repos) == 22
    internac = repos['aleerp-frontend-international']
    ale = repos['sinergiaerp-frontend']
    assert internac['url'] == 'https://git-codecommit.us-east-2.amazonaws.com/v1/repos/aleerp-frontend-international'
    assert ale['url'] == 'https://git-codecommit.us-east-2.amazonaws.com/v1/repos/sinergiaerp-frontend'
    assert internac['relacion'] == {'tipo': 'version-internacional-de', 'repo': 'sinergiaerp-frontend'}
    assert internac['contexto'] == 'app/AGENTS.md'
    # Backend legacy del ERP, citado en Jenkinsfile/Dockerfile de aleerp-backend-international
    assert repos['sinergiaerp-backend-full']['tipo'] == 'backend'
    assert repos['sinergiaerp-backend-full']['url'] == CATALOGO['url_base'] + 'sinergiaerp-backend-full'
    # Codependencia legacy: frontend y backend legacy no se mezclan con otros proyectos
    assert repos['sinergiaerp-frontend']['relacion']['repo'] == 'aleerp-frontend-international'
    assert 'codependiente' in repos['sinergiaerp-frontend']['descripcion'].lower()
    assert 'codependiente' in repos['sinergiaerp-backend-full']['descripcion'].lower()
    # Proyectos del mapa CONTEXTO-HIS.md
    for rid in ('his-frontend-v2', 'his-mf-transversales', 'his-mf-odontologia',
                'his-mf-financial', 'his-mf-librerias', 'his-ms-backend-admisiones',
                'his-ms-backend-agenda', 'his-ms-backend-parameter', 'his-ms-backend-security',
                'his-ms-backend-terceros', 'his-ms-odontologia', 'his-ms-transversales',
                'his-ms-financial', 'his-ms-files', 'his-prints-api',
                'his-ms-backend-liquibase', 'his-ms-library'):
        assert rid in repos, f'falta {rid}'
        assert repos[rid]['alcance'], f'{rid} sin alcance'
    # Todas las URLs están confirmadas (un repo nuevo sin confirmar llevaría null)
    assert [rid for rid, r in repos.items() if r['url'] is None] == []


def test_politica_seleccion_repos():
    """Política de selección de repositorios: legacy cerrado, ERP internacional e impresiones."""
    pol = MAPA['politica_seleccion_repos']
    legacy = pol['legacy_erp']
    assert len(legacy['repos']) == 2
    assert 'sinergiaerp-frontend' in legacy['repos'] and 'sinergiaerp-backend-full' in legacy['repos']
    assert 'no se deben usar otros proyectos' in legacy['regla'].lower()
    assert 'pregunta' in legacy['si_la_hu_pide_algo_de_otros_proyectos'].lower()
    intl = pol['erp_internacional']
    assert intl['frontend'] == 'aleerp-frontend-international'
    assert intl['backend_principal'] == 'aleerp-backend-international'
    assert 'his-ms-backend-security' in intl['dependencias']
    imp = intl['impresiones']
    assert imp['backend_actual'] == 'aleerp-backend-international'
    assert imp['destino'] == 'his-prints-api'
    assert 'pregunta' in intl['regla_seleccion_backend'].lower()
    assert intl['nuevas_hu_con_his']


def test_flujo_git():
    """Flujo de ramas antes de tocar código y política de contratos API."""
    flujo = MAPA['flujo_git']
    assert flujo['rama_base'] == 'develop'
    assert len(flujo['pasos']) >= 4
    assert any('develop' in p for p in flujo['pasos'])
    assert any('epica' in p.lower() for p in flujo['pasos'])
    assert 'contratos_api' in flujo and 'frontend' in flujo['contratos_api'].lower()
    assert flujo['aplica_a']


def test_informacion_por_rol():
    """Cada rol tiene sus propios puntos de importancia de la HU."""
    roles = MAPA['informacion_por_rol']
    for rol in ('back', 'front', 'fullstack', 'qa', 'uiux', 'sec', 'analisis_y_coordinacion'):
        assert rol in roles, f'falta rol {rol}'
        assert isinstance(roles[rol]['necesita'], list) and roles[rol]['necesita']
        assert isinstance(roles[rol]['no_necesita'], list)
    assert 'diseño' in ' '.join(roles['back']['no_necesita']).lower()
    assert 'migraciones' in ' '.join(roles['front']['no_necesita']).lower()


def test_mapa_tiene_alcance_y_multi_repo():
    assert 'MÁS DE UN' in MAPA['principio_multi_repo']
    assert len(MAPA['alcance_funcional']) >= 13
    assert len(MAPA['puertos_y_prefijos']) >= 15
    assert len(MAPA['rabbitmq']) == 4
    assert 'his-ms-backend-liquibase' in MAPA['rutas_clave']['migraciones_y_seeders_his']


def _mutar(cambio):
    copia = copy.deepcopy(CATALOGO)
    cambio(copia['repositorios'][0])
    return copia


def test_id_invalido():
    errores = validar_repositorios(_mutar(lambda r: r.update(id='Repo/Malo')), ESQUEMA)
    assert any('id' in e for e in errores)


def test_url_invalida():
    errores = validar_repositorios(_mutar(lambda r: r.update(url='no-es-url')), ESQUEMA)
    assert any('url' in e for e in errores)


def test_url_null_valida():
    assert validar_repositorios(_mutar(lambda r: r.update(url=None)), ESQUEMA) == []


def test_id_duplicado():
    copia = copy.deepcopy(CATALOGO)
    copia['repositorios'][1]['id'] = copia['repositorios'][0]['id']
    errores = validar_repositorios(copia, ESQUEMA)
    assert any('duplicado' in e for e in errores)


def test_relacion_repo_inexistente():
    errores = validar_repositorios(
        _mutar(lambda r: r.update(relacion={'tipo': 'version-internacional-de', 'repo': 'no-existe'})),
        ESQUEMA)
    assert any('relacion.repo' in e for e in errores)


def test_contexto_invalido():
    errores = validar_repositorios(_mutar(lambda r: r.update(contexto='reglas.md')), ESQUEMA)
    assert any('contexto' in e for e in errores)


def test_mapa_repo_inexistente():
    copia = copy.deepcopy(MAPA)
    copia['alcance_funcional'][0]['backend'] = ['no-existe']
    errores = validar_mapa_ecosistema(copia, CATALOGO)
    assert any('no-existe' in e for e in errores)


def test_generacion_markdown_y_skills():
    """La documentación generada y las 7 skills reflejan catálogo y mapa."""
    tabla = tabla_repositorios(CATALOGO, detallada=True)
    for repo in CATALOGO['repositorios']:
        assert repo['id'] in tabla
        assert repo['url'] or 'URL por confirmar' in tabla
    seccion = seccion_repositorios(CATALOGO, MAPA)
    assert 'más de un proyecto/repositorio' in seccion
    assert 'ERP Internacional' in seccion and 'Ale ERP' in seccion
    assert 'A dónde apuntar según la funcionalidad' in seccion
    assert 'his-ms-backend-liquibase' in tabla_alcance(MAPA)

    ctx = os.path.join(SF, 'dist', 'contexto')
    for archivo in ('REPOSITORIOS.md', 'repositorios.json', 'MAPA-ECOSISTEMA.md',
                    'mapa-ecosistema.json', 'AGENTS.md', 'CLAUDE.md'):
        path = os.path.join(ctx, archivo)
        assert os.path.isfile(path), f'falta {archivo} (¿corriste build.py?)'
        contenido = open(path, encoding='utf-8').read()
        assert 'aleerp-frontend-international' in contenido
        assert 'sinergiaerp-frontend' in contenido
        assert 'his-ms-backend-liquibase' in contenido
    with open(os.path.join(ctx, 'repositorios.json'), encoding='utf-8') as f:
        assert __import__('json').load(f) == CATALOGO
    with open(os.path.join(ctx, 'mapa-ecosistema.json'), encoding='utf-8') as f:
        assert __import__('json').load(f) == MAPA

    skills = sorted(glob.glob(os.path.join(SF, 'src', 'agentes', '*', 'SKILL.md')))
    assert len(skills) >= 7, f"se esperaban al menos 7 agentes, hay {len(skills)}"

    # Los 7 agentes core (coordinadores/flujo) deben reflejar catálogo y mapa multi-repo.
    # Los agentes utilitarios (qa-*, preanalisis, rfp, diseno, diagrama, dbml, flujo-analista)
    # no llevan el catálogo completo; sólo se exige a los core.
    CORE = {'sinergia-manager', 'sinergia-lider', 'sinergia-equipo', 'sinergia-hu', 'sinergia-flujo', 'sinergia-auditor', 'sinergia-registro'}
    presentes = {os.path.basename(os.path.dirname(p)) for p in skills}
    faltan = CORE - presentes
    assert not faltan, f"faltan agentes core: {sorted(faltan)}"

    for nombre in sorted(CORE):
        path = os.path.join(SF, 'src', 'agentes', nombre, 'SKILL.md')
        contenido = open(path, encoding='utf-8').read()
        assert '## Mapa de impacto multi-repo (antes de tocar código)' in contenido, path
        # La tabla copiada en cada agente debe tener los mismos repos y URLs que el catálogo
        bloque = contenido.split('## Repositorios del ecosistema (catálogo)')[1].split('\n## ')[0]
        filas = [[c.strip() for c in l.strip('|').split('|')] for l in bloque.splitlines() if l.startswith('| `')]
        urls = {f[0].strip('`'): f[4] for f in filas}
        esperadas = {r['id']: r['url'] or '— (URL por confirmar)' for r in CATALOGO['repositorios']}
        assert urls == esperadas, f'{path}: tabla de repositorios distinta del catálogo'
        assert f'Los {len(esperadas)} proyectos del ecosistema' in bloque, path
        assert 'puede necesitar o afectar más de un proyecto/repositorio' in contenido, path
        assert '## Antes de tocar código: ramas, contratos API e información de la HU por rol' in contenido, path
        assert 'git checkout develop' in contenido, path
        assert 'prefijo de la épica' in contenido, path
        assert 'contratos API' in contenido, path
        assert 'frontend' in contenido and 'backend' in contenido, path
        assert '## Repositorios del ecosistema (catálogo)' in contenido, path
        assert 'https://git-codecommit.us-east-2.amazonaws.com/v1/repos/sinergiaerp-frontend' in contenido, path
        for repo in CATALOGO['repositorios']:
            assert f"`{repo['id']}`" in contenido, (path, repo['id'])
        # Información por rol
        assert 'back' in contenido and 'front' in contenido and 'fullstack' in contenido, path
        assert 'migraciones' in contenido.lower(), path
        assert 'diseño' in contenido.lower(), path


if __name__ == '__main__':
    for nombre, fn in sorted(list(globals().items())):
        if nombre.startswith('test_') and callable(fn):
            fn()
    print('✓ Todos los tests de repositorios y mapa pasaron')
