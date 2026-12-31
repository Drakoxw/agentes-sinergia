#!/usr/bin/env python3
"""Tests unitarios para build.py: esquemas inválidos."""
import os
import sys
import json
import tempfile
import shutil
import zipfile

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SF)

import build
from src.esquema import validar_manifest, cargar_esquema

def test_manifest_invalido_sin_name():
    """Manifiesto sin campo name debe fallar."""
    esquema = cargar_esquema()
    manifest = {
        "trigger": "@sinergia-hu",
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

def test_subagentes_por_trigger():
    """Cada trigger genera un subagente, también los compuestos."""
    assert build.subagentes_de("@sinergia-hu") == ["sinergia-hu"]
    assert build.subagentes_de("@sinergia-dev/@sinergia-qa/@sinergia-uiux/@sinergia-sec") == ["sinergia-dev", "sinergia-qa", "sinergia-uiux", "sinergia-sec"]

def test_nombres_de_subagente():
    """Con el prefijo sinergia- el nombre del subagente es el rol; claude.ai exige 3+ caracteres."""
    assert build.nombre_subagente("sinergia-hu") == "sinergia-hu"
    assert build.nombre_subagente("sinergia-qa") == "sinergia-qa"
    assert build.nombre_subagente("sinergia-dev") == "sinergia-dev"
    try:
        build.nombre_subagente("ab")
    except ValueError:
        pass
    else:
        raise AssertionError("Debe rechazar nombres de menos de 3 caracteres")
    texto = build.generar_subagente("sinergia-qa", "@sinergia-dev/@sinergia-qa/@sinergia-uiux/@sinergia-sec", "Roles", "cuerpo")
    assert "name: sinergia-qa" in texto and "actúa solo como @sinergia-qa." in texto

def test_plugin_claude_trae_subagentes():
    """El plugin lleva agents/<trigger>.md con frontmatter válido, en carpeta y zip."""
    dist_real = build.DIST
    with tempfile.TemporaryDirectory() as tmp:
        build.DIST = tmp
        try:
            agentes = sorted(os.listdir(build.SRC))
            for a in agentes:
                destino = os.path.join(tmp, "codex", "skills", a)
                os.makedirs(destino)
                shutil.copy(os.path.join(build.SRC, a, "SKILL.md"), destino)
            build.construir_plugin_claude(agentes, "0.0.0")
        finally:
            build.DIST = dist_real

        esperados = set()
        for a in agentes:
            with open(os.path.join(build.SRC, a, "manifest.yaml"), encoding="utf-8") as f:
                esperados.update(build.nombre_subagente(r) for r in build.subagentes_de(build.parse_simple_yaml(f.read())["trigger"]))
        carpeta = os.path.join(tmp, "claude", "skill", "agents")
        assert set(os.listdir(carpeta)) == {f"{n}.md" for n in esperados}
        for n in esperados:
            with open(os.path.join(carpeta, f"{n}.md"), encoding="utf-8") as f:
                fm, body = build.parse_frontmatter(f.read())
            assert fm.get("name") == n and fm.get("description"), f"Frontmatter inválido en {n}"
            assert "Modo subagente" in body, f"Faltan las reglas de subagente en {n}"
        with zipfile.ZipFile(os.path.join(tmp, "claude", "plugin-skill.zip")) as z:
            assert {f"agents/{n}.md" for n in esperados} <= set(z.namelist())

if __name__ == "__main__":
    test_manifest_invalido_sin_name()
    test_manifest_invalido_trigger_mal()
    test_manifest_invalido_level_no_int()
    test_manifest_invalido_category_mala()
    test_manifest_invalido_tags_vacias()
    test_manifest_valido()
    test_subagentes_por_trigger()
    test_nombres_de_subagente()
    test_plugin_claude_trae_subagentes()
    print("✓ Todos los tests de esquemas pasaron")
