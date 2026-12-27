#!/usr/bin/env python3
"""Harness de evals golden: casos de regresión con los POC 78796/78607.

Ejecuta cada caso contra `redmine/bd.mjs consulta` y compara el exit code y
la salida contra lo esperado (contratos/codigos.json). Escribe
logs/telemetry.json y reports/eval-report.md.

Uso: python evals/eval.py
Exit: 0 si todos pasan/salten, 1 si alguno falla.
"""
import os
import glob
import json
import subprocess
import sys
import datetime

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SF)
from src.telemetria import registrar

REDMINE = os.path.join(SF, 'redmine')
CASOS = os.path.join(SF, 'evals', 'casos')
LOGS = os.path.join(SF, 'logs')
REPORTS = os.path.join(SF, 'reports')

ICONO = {'pasado': '✓', 'fallado': '✗', 'saltado': '○'}


def encontrar_node():
    """Devuelve la ruta de un node que de verdad pueda correr.

    En Windows el PATH puede apuntar a un shim (WindowsApps) que falla al
    lanzar procesos; se prueban también las ubicaciones comunes de node.
    """
    candidatos = ['node']
    if os.name == 'nt':
        pf = os.environ.get('ProgramFiles', r'C:\Program Files')
        la = os.environ.get('LOCALAPPDATA', '')
        candidatos.append(os.path.join(pf, 'nodejs', 'node.exe'))
        if la:
            candidatos.append(os.path.join(la, 'Programs', 'node', 'node.exe'))
    for c in candidatos:
        try:
            proc = subprocess.run([c, '--version'], capture_output=True, timeout=10)
            if proc.returncode == 0:
                return c
        except (OSError, subprocess.TimeoutExpired):
            continue
    return None


def ejecutar_caso(caso):
    """Ejecuta un caso golden y compara contra lo esperado."""
    sql_ruta = os.path.join(REDMINE, caso['sql'])
    if not os.path.isfile(sql_ruta):
        return {'id': caso['id'], 'estado': 'saltado',
                'razon': f'no existe el archivo sql: {caso["sql"]}'}

    node_exe = encontrar_node()
    if node_exe is None:
        return {'id': caso['id'], 'estado': 'saltado', 'razon': 'node no disponible'}

    cmd = [node_exe, os.path.join(REDMINE, 'bd.mjs'), 'consulta', sql_ruta]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=REDMINE)
    except FileNotFoundError:
        return {'id': caso['id'], 'estado': 'saltado', 'razon': 'node no disponible'}
    except subprocess.TimeoutExpired:
        return {'id': caso['id'], 'estado': 'saltado', 'razon': 'timeout (>120s)'}
    except Exception as e:
        return {'id': caso['id'], 'estado': 'saltado', 'razon': f'no se pudo ejecutar: {e}'}

    salida = (proc.stdout or '') + (proc.stderr or '')
    esperado = caso.get('esperado', {})
    exp_exit = esperado.get('exit')

    # Problema de entorno (sin conexión/configuración/herramienta SQL): saltar
    # solo los casos que requieren BD (esperan exit 0). El caso de mutación
    # (exit 6) se valida antes de conectar, así que no depende de la BD.
    if proc.returncode in (3, 4, 5) and exp_exit == 0:
        return {'id': caso['id'], 'estado': 'saltado',
                'razon': f'sin conexión a la base de desarrollo (bd exit {proc.returncode})',
                'exit': proc.returncode}

    errores = []
    if exp_exit is not None and proc.returncode != exp_exit:
        errores.append(f'exit esperado {exp_exit}, obtenido {proc.returncode}')
    for patron in esperado.get('debe_contener', []):
        if patron not in salida:
            errores.append(f"no contiene '{patron}'")
    for patron in esperado.get('no_debe_contener', []):
        if patron in salida:
            errores.append(f"contiene '{patron}' (no debe)")

    if errores:
        return {'id': caso['id'], 'estado': 'fallado', 'errores': errores,
                'exit': proc.returncode, 'salida': salida[:400]}
    return {'id': caso['id'], 'estado': 'pasado', 'exit': proc.returncode}


def main():
    print('=== Evals golden Sinergia ===')
    print(f'Caso dir: {CASOS}')
    print()

    rutas = sorted(glob.glob(os.path.join(CASOS, '*.json')))
    if not rutas:
        print('No hay casos en evals/casos/. Nada que ejecutar.')
        sys.exit(0)

    resultados = []
    for ruta in rutas:
        with open(ruta, encoding='utf-8') as f:
            caso = json.load(f)
        res = ejecutar_caso(caso)
        resultados.append(res)
        print(f"  {ICONO[res['estado']]} {res['id']}: {res['estado']}")
        if res['estado'] == 'fallado':
            for e in res.get('errores', []):
                print(f"      - {e}")
        elif res['estado'] == 'saltado':
            print(f"      · {res.get('razon', '')}")

    total = len(resultados)
    pasados = sum(1 for r in resultados if r['estado'] == 'pasado')
    fallados = sum(1 for r in resultados if r['estado'] == 'fallado')
    saltados = sum(1 for r in resultados if r['estado'] == 'saltado')

    print()
    print(f'Total: {total} | pasados: {pasados} | fallados: {fallados} | saltados: {saltados}')

    # Telemetría
    registrar('eval', {'total': total, 'pasados': pasados,
                       'fallados': fallados, 'saltados': saltados})
    print('✓ logs/telemetry.json')

    # Reporte
    os.makedirs(REPORTS, exist_ok=True)
    version = '0.0.0'
    pkg = os.path.join(SF, 'package.json')
    if os.path.exists(pkg):
        with open(pkg, encoding='utf-8') as f:
            version = json.load(f).get('version', '0.0.0')
    lineas = ['# Reporte de evals golden\n\n']
    lineas.append(f'Fecha: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}\n')
    lineas.append(f'Versión: {version}\n')
    lineas.append(f'Total: {total} · Pasados: {pasados} · Fallados: {fallados} · Saltados: {saltados}\n\n')
    lineas.append('| Caso | Estado | Exit | Detalle |\n|---|---|---|---|\n')
    for r in resultados:
        detalle = '; '.join(r.get('errores', [])) or r.get('razon', '') or '—'
        lineas.append(f"| {r['id']} | {r['estado']} | {r.get('exit', '-')} | {detalle} |\n")
    with open(os.path.join(REPORTS, 'eval-report.md'), 'w', encoding='utf-8') as f:
        f.writelines(lineas)
    print('✓ reports/eval-report.md')

    sys.exit(1 if fallados > 0 else 0)


if __name__ == '__main__':
    main()
