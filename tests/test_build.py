#!/usr/bin/env python3
"""Tests unitarios para build.py: esquemas inválidos."""
import os
import sys
import json
import tempfile
import shutil

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SF)

from src.esquema import validar_manifest, cargar_esquema

def test_manifest_invalido_sin_name():
    """Manifiesto sin campo name debe fallar."""
    esquema = cargar_esquema()
    manifest = {
        "trigger": "@hu",
        "level": 0,
        "role": "analista",
        "category": "analysis",
        "tags": ["hu", "analisis"]
    }
    errores = validar_manifest(manifest, "test", esquema)
    assert len(errores) > 0, "Debe fallar por falta de name"
    assert any("name" in e for e in errores), "Error debe mencionar name"

def test_manifest_invalido_trigger_mal():
    """Manifiesto con trigger inválido debe fallar."""
    esquema = cargar_esquema()
    manifest = {
        "name": "test",
        "trigger": "invalid-trigger",
        "level": 0,
        "role": "analista",
        "category": "analysis",
        "tags": ["hu", "analisis"]
    }
    errores = validar_manifest(manifest, "test", esquema)
    assert len(errores) > 0, "Debe fallar por trigger inválido"
    assert any("trigger" in e for e in errores), "Error debe mencionar trigger"

def test_manifest_invalido_level_no_int():
    """Manifiesto con level no entero ni null debe fallar."""
    esquema = cargar_esquema()
    manifest = {
        "name": "test",
        "trigger": "@test",
        "level": "abc",
        "role": "analista",
        "category": "analysis",
        "tags": ["hu", "analisis"]
    }
    errores = validar_manifest(manifest, "test", esquema)
    assert len(errores) > 0, "Debe fallar por level no entero"
    assert any("level" in e for e in errores), "Error debe mencionar level"

def test_manifest_invalido_category_mala():
    """Manifiesto con category inválida debe fallar."""
    esquema = cargar_esquema()
    manifest = {
        "name": "test",
        "trigger": "@test",
        "level": 0,
        "role": "analista",
        "category": "invalid-category",
        "tags": ["hu", "analisis"]
    }
    errores = validar_manifest(manifest, "test", esquema)
    assert len(errores) > 0, "Debe fallar por category inválida"
    assert any("category" in e for e in errores), "Error debe mencionar category"

def test_manifest_invalido_tags_vacias():
    """Manifiesto sin tags debe fallar."""
    esquema = cargar_esquema()
    manifest = {
        "name": "test",
        "trigger": "@test",
        "level": 0,
        "role": "analista",
        "category": "analysis",
        "tags": []
    }
    errores = validar_manifest(manifest, "test", esquema)
    assert len(errores) > 0, "Debe fallar por tags vacías"
    assert any("tags" in e for e in errores), "Error debe mencionar tags"

def test_manifest_valido():
    """Manifiesto válido debe pasar."""
    esquema = cargar_esquema()
    manifest = {
        "name": "test",
        "trigger": "@test",
        "level": 0,
        "role": "analista",
        "category": "analysis",
        "tags": ["hu", "analisis"]
    }
    errores = validar_manifest(manifest, "test", esquema)
    assert len(errores) == 0, "No debe haber errores"

if __name__ == "__main__":
    test_manifest_invalido_sin_name()
    test_manifest_invalido_trigger_mal()
    test_manifest_invalido_level_no_int()
    test_manifest_invalido_category_mala()
    test_manifest_invalido_tags_vacias()
    test_manifest_valido()
    print("✓ Todos los tests de esquemas pasaron")
