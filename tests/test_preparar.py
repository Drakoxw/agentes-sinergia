#!/usr/bin/env python3
"""Tests unitarios para preparar.sh/.ps1: estructura y códigos de salida."""
import os
import sys
import subprocess

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_preparar_sh_existe():
    """preparar.sh debe existir."""
    ruta = os.path.join(SF, 'redmine', 'preparar.sh')
    assert os.path.exists(ruta), "preparar.sh no existe"

def test_preparar_ps1_existe():
    """preparar.ps1 debe existir."""
    ruta = os.path.join(SF, 'redmine', 'preparar.ps1')
    assert os.path.exists(ruta), "preparar.ps1 no existe"

def test_preparar_sh_estructura():
    """preparar.sh debe tener la estructura correcta."""
    ruta = os.path.join(SF, 'redmine', 'preparar.sh')
    with open(ruta, encoding='utf-8') as f:
        contenido = f.read()
    
    # Verificar que tiene los flags correctos
    assert '--instalar' in contenido, "preparar.sh debe tener --instalar"
    assert '--evals' in contenido, "preparar.sh debe tener --evals"
    assert '--agente' in contenido, "preparar.sh debe tener --agente"
    
    # Verificar que tiene los códigos de salida
    assert 'exit 0' in contenido, "preparar.sh debe tener exit 0"
    assert 'exit 1' in contenido, "preparar.sh debe tener exit 1"
    assert 'exit 2' in contenido, "preparar.sh debe tener exit 2"

def test_preparar_ps1_estructura():
    """preparar.ps1 debe tener la estructura correcta."""
    ruta = os.path.join(SF, 'redmine', 'preparar.ps1')
    with open(ruta, encoding='utf-8') as f:
        contenido = f.read()
    
    # Verificar que tiene los flags correctos
    assert '-Instalar' in contenido, "preparar.ps1 debe tener -Instalar"
    assert '-Evals' in contenido, "preparar.ps1 debe tener -Evals"
    assert '-Agente' in contenido, "preparar.ps1 debe tener -Agente"
    
    # Verificar que tiene los códigos de salida
    assert 'exit 0' in contenido, "preparar.ps1 debe tener exit 0"
    assert 'exit 1' in contenido, "preparar.ps1 debe tener exit 1"
    assert 'exit 2' in contenido, "preparar.ps1 debe tener exit 2"

def test_herramientas_txt_agentes():
    """herramientas.txt debe tener los agentes correctos."""
    ruta = os.path.join(SF, 'redmine', 'herramientas.txt')
    with open(ruta, encoding='utf-8') as f:
        contenido = f.read()
    
    agentes_esperados = ['hu', 'flujo', 'lider', 'manager', 'dev', 'qa', 'uiux', 'sec', 'auditor', 'registro']
    for agente in agentes_esperados:
        assert agente in contenido, f"herramientas.txt debe mencionar {agente}"

if __name__ == "__main__":
    test_preparar_sh_existe()
    test_preparar_ps1_existe()
    test_preparar_sh_estructura()
    test_preparar_ps1_estructura()
    test_herramientas_txt_agentes()
    print("✓ Todos los tests de preparar.sh/.ps1 pasaron")
