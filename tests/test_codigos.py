#!/usr/bin/env python3
"""Tests unitarios para códigos de salida de bd.mjs: 1, 3, 4, 5."""
import os
import sys
import subprocess
import tempfile
import shutil

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_codigo_1_error_general():
    """bd.mjs debe manejar error general (codigo 1)."""
    # Ejecutar bd.mjs con acción inválida
    result = subprocess.run(
        ['node', os.path.join(SF, 'redmine', 'bd.mjs'), 'accion-invalida'],
        capture_output=True,
        text=True,
        cwd=SF
    )
    # Debe devolver codigo 1 (error general)
    assert result.returncode == 1, f"Esperado codigo 1, obtenido {result.returncode}"

def test_codigo_3_falta_herramienta_sql():
    """bd.mjs debe manejar falta de herramienta SQL (codigo 3)."""
    # Este test requiere que psql no esté instalado
    # Si psql está instalado, el test se salta
    result = subprocess.run(
        ['node', os.path.join(SF, 'redmine', 'bd.mjs'), 'probar'],
        capture_output=True,
        text=True,
        cwd=SF
    )
    # Si el codigo es 3, está bien; si es 0, psql está instalado
    if result.returncode == 3:
        assert 'No encontré psql' in result.stderr or 'No encontré psql' in result.stdout
    elif result.returncode == 0:
        # psql está instalado, el test se salta
        print("○ Test saltado: psql está instalado")
    else:
        raise AssertionError(f"Código inesperado: {result.returncode}")

def test_codigo_4_falta_configurar():
    """bd.mjs debe manejar falta de configuración (codigo 4)."""
    # Crear un .env temporal vacío
    env_path = os.path.join(SF, 'redmine', '.env')
    backup_path = env_path + '.backup'
    
    if os.path.exists(env_path):
        shutil.copy(env_path, backup_path)
    
    try:
        # Crear .env vacío
        with open(env_path, 'w') as f:
            f.write('')
        
        # Ejecutar bd.mjs probar
        result = subprocess.run(
            ['node', os.path.join(SF, 'redmine', 'bd.mjs'), 'probar'],
            capture_output=True,
            text=True,
            cwd=SF
        )
        # Debe devolver codigo 4 (falta configurar)
        assert result.returncode == 4, f"Esperado codigo 4, obtenido {result.returncode}"
    finally:
        # Restaurar .env original
        if os.path.exists(backup_path):
            shutil.move(backup_path, env_path)
        else:
            os.remove(env_path)

def test_codigo_5_no_conecta():
    """bd.mjs debe manejar no conecta (codigo 5)."""
    # Este test requiere que la conexión falle
    # Si la conexión funciona, el test se salta
    result = subprocess.run(
        ['node', os.path.join(SF, 'redmine', 'bd.mjs'), 'probar'],
        capture_output=True,
        text=True,
        cwd=SF
    )
    # Si el codigo es 5, está bien; si es 0, la conexión funciona
    if result.returncode == 5:
        assert 'no se pudo conectar' in result.stderr or 'no se pudo conectar' in result.stdout
    elif result.returncode == 0:
        # conexión funciona, el test se salta
        print("○ Test saltado: conexión funciona")
    else:
        raise AssertionError(f"Código inesperado: {result.returncode}")

if __name__ == "__main__":
    test_codigo_1_error_general()
    test_codigo_3_falta_herramienta_sql()
    test_codigo_4_falta_configurar()
    test_codigo_5_no_conecta()
    print("✓ Todos los tests de códigos de salida pasaron")
