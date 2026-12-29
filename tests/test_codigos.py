#!/usr/bin/env python3
"""Tests unitarios para códigos de salida de bd.mjs: 1, 3, 4, 5.

Corren sobre una copia temporal de los .mjs con su propio .env: nunca leen ni
modifican el redmine/.env del desarrollador, ni se conectan a su base.
"""
import glob
import os
import shutil
import subprocess
import tempfile

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which('node') or 'node'

# Puerto 1 en local: la conexión se rechaza de inmediato
ENV_SIN_SERVIDOR = ('DB_HOST=127.0.0.1\nDB_PORT=1\nDB_DATABASE=dev_test\n'
                    'DB_USERNAME=prueba\nDB_PASSWORD=prueba\n')


def correr_bd(accion, env_kit=None, sin_psql=False):
    """Corre bd.mjs en una carpeta temporal; env_kit es el contenido de su .env."""
    with tempfile.TemporaryDirectory() as tmp:
        for ruta in glob.glob(os.path.join(SF, 'redmine', '*.mjs')):
            shutil.copy(ruta, tmp)
        if env_kit is not None:
            with open(os.path.join(tmp, '.env'), 'w', encoding='utf-8') as f:
                f.write(env_kit)
        entorno = dict(os.environ)
        if sin_psql:
            entorno['PATH'] = tmp
            entorno['ProgramFiles'] = tmp
        return subprocess.run([NODE, os.path.join(tmp, 'bd.mjs'), accion],
                              capture_output=True, text=True, encoding='utf-8',
                              cwd=tmp, env=entorno)


def verificar(result, codigo, texto=None):
    salida = result.stdout + result.stderr
    assert result.returncode == codigo, f"Esperado codigo {codigo}, obtenido {result.returncode}: {salida}"
    if texto:
        assert texto in salida, f"Falta '{texto}' en: {salida}"


def test_codigo_1_error_general():
    """Acción inválida: codigo 1."""
    verificar(correr_bd('accion-invalida'), 1)


def test_codigo_3_falta_herramienta_sql():
    """Sin psql ni pg: codigo 3."""
    verificar(correr_bd('probar', ENV_SIN_SERVIDOR, sin_psql=True), 3, 'No encontré psql')


def test_codigo_4_falta_configurar():
    """.env vacío o inexistente: codigo 4."""
    verificar(correr_bd('probar', ''), 4)
    verificar(correr_bd('probar'), 4)


def test_codigo_5_no_conecta():
    """Servidor inexistente: codigo 5 (requiere psql)."""
    if not shutil.which('psql'):
        print("○ Test saltado: psql no está instalado")
        return
    verificar(correr_bd('probar', ENV_SIN_SERVIDOR), 5, 'No se pudo conectar')


if __name__ == "__main__":
    test_codigo_1_error_general()
    test_codigo_3_falta_herramienta_sql()
    test_codigo_4_falta_configurar()
    test_codigo_5_no_conecta()
    print("✓ Todos los tests de códigos de salida pasaron")
