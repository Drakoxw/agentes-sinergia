#!/usr/bin/env python3
"""Llena el formato de casos de prueba y evidencia por HU.

Sigue el formato ya establecido en la plantilla `docs/plantillas/plantilla_casos_de_uso_y_prueba.xlsx`.
El agente @sinergia-qa-integral usa esta herramienta para generar, por cada HU, los
casos de prueba (CP-NNN) y las evidencias (capturas) antes del visto bueno de
deploy a producción.

Uso:
  python src/qa/llenar_evidencia.py --hu 66612 --casos casos.json --epica 66600 [--carpeta <ruta>]

Guarda <carpeta>/Epica-<id>/_Casos_de_uso_y_prueba_<hu>.xlsx. Sin --carpeta usa el
escritorio del usuario; sin --epica, la subcarpeta Sin-epica. Si el reporte ya existe
crea otro numerado (_2, _3...) y no lo sobrescribe. --salida fija la ruta exacta.

`casos.json` es una lista de casos:
  [
    {
      "id": "CP-001",
      "nombre": "Validación de consecutivo incremental",
      "caso_uso": "US-66612",              (opcional)
      "prioridad": "Alta",                 (Alta/Media/Baja)
      "precondiciones": "- Usuario con permisos ...",
      "pasos": "1. ...\n2. ...",
      "esperado": "...",
      "obtenido": "...",
      "estado": "PASO",                    (PASO/FALLO)
      "evidencia": ["captura1.png", ...]   (opcional; rutas a capturas)
    },
    ...
  ]

Hojas generadas:
  - "Casos de pruebas": encabezado + filas de CP (9 columnas: ID, nombre, caso
    de uso asociado, prioridad, precondiciones, pasos, resultado esperado,
    resultado obtenido, PASO/FALLO).
  - "Evidencia": cada caso enlaza su ID/Nombre por fórmula
    (='Casos de pruebas'!A<n> / !B<n>); las capturas se pegan en filas con
    B:Z combinado (una fila por captura). Cada fila de captura mide 10 cm de
    alto y la imagen ocupa hasta 17 cm de ancho x 10 cm de alto, sin deformarse.

Un reporte por HU: --hu recibe un solo número y se rechazan los casos cuyo
`caso_uso` (US-<id>) sea de otra HU. Al terminar lista los casos en FALLO.

Códigos de salida: 0 ok · 1 error de uso · 2 falta algo (archivo, caso o imagen).
"""
import argparse
import json
import os
import re
import subprocess
import sys

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.styles import Alignment, Font

# Anchos de columna tomados de la plantilla plantilla_casos_de_uso_y_prueba.xlsx
ANCHOS_CP = {'A': 6.63, 'B': 19.5, 'C': 6.25, 'D': 8.0, 'E': 37.0,
             'F': 38.0, 'G': 31.38, 'H': 35.63, 'I': 11.13}
ENCABEZADOS_CP = ['ID', 'Nombre del Caso de Prueba', 'Caso de Uso Asociado',
                  'Prioridad', 'Precondiciones', 'Pasos de Prueba',
                  'Resultado esperado', 'Resultado Obtenido', 'PASO/FALLO']
CAMPOS_REQUERIDOS = ['id', 'nombre', 'prioridad', 'precondiciones', 'pasos',
                     'esperado', 'obtenido', 'estado']
ESTADOS_VALIDOS = {'PASO', 'FALLO'}
PRIORIDADES_VALIDAS = {'Alta', 'Media', 'Baja'}
ALTURA_EVIDENCIA = 283.5  # puntos = 10 cm: alto de la fila de evidencia (una captura)
EMU_POR_CM = 360000
IMAGEN_ANCHO_CM = 17
IMAGEN_ALTO_CM = 10


def escritorio():
    """Carpeta del escritorio del usuario, en su idioma (Escritorio, Desktop...)."""
    home = os.path.expanduser('~')
    candidatas = []
    if sys.platform == 'win32':
        # El registro da la ruta real aunque OneDrive haya movido el escritorio
        try:
            import winreg
            clave = r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave) as k:
                candidatas.append(os.path.expandvars(winreg.QueryValueEx(k, 'Desktop')[0]))
        except OSError:
            pass
    elif sys.platform != 'darwin':
        try:
            r = subprocess.run(['xdg-user-dir', 'DESKTOP'], capture_output=True, text=True)
            candidatas.append(r.stdout.strip())
        except OSError:
            pass
    candidatas += [os.path.join(home, n) for n in ('Desktop', 'Escritorio')]
    for c in candidatas:
        # xdg-user-dir responde la carpeta personal cuando no hay escritorio configurado
        if c and os.path.isdir(c) and os.path.realpath(c) != os.path.realpath(home):
            return c
    return None


def ruta_reporte(carpeta, epica, hu):
    """Ruta libre del reporte de la HU dentro de la carpeta de su épica (la crea si falta)."""
    destino = os.path.join(carpeta, f'Epica-{epica}' if epica else 'Sin-epica')
    os.makedirs(destino, exist_ok=True)
    base = os.path.join(destino, f'_Casos_de_uso_y_prueba_{hu}')
    ruta, n = f'{base}.xlsx', 2
    while os.path.exists(ruta):
        ruta, n = f'{base}_{n}.xlsx', n + 1
    return ruta


def anclar_imagen(img, fila):
    """Ancla la imagen en B<fila>, al mayor tamaño que quepa en 17 x 10 cm sin deformarla."""
    escala = min(IMAGEN_ANCHO_CM * EMU_POR_CM / img.width, IMAGEN_ALTO_CM * EMU_POR_CM / img.height)
    tam = XDRPositiveSize2D(round(img.width * escala), round(img.height * escala))
    img.anchor = OneCellAnchor(_from=AnchorMarker(col=1, row=fila - 1), ext=tam)
    return img


def validar_casos(casos, hu):
    """Devuelve lista de errores de los casos (vacía = todo válido)."""
    errores = []
    for i, caso in enumerate(casos):
        if not isinstance(caso, dict):
            errores.append(f"caso[{i}] debe ser un objeto")
            continue
        for campo in CAMPOS_REQUERIDOS:
            if not caso.get(campo):
                errores.append(f"caso[{i}] falta el campo '{campo}'")
        estado = caso.get('estado', '')
        if estado and estado not in ESTADOS_VALIDOS:
            errores.append(f"caso[{i}] estado '{estado}' no es PASO/FALLO")
        otra = re.search(r'\b(?:US|HU)[\s#-]*(\d+)', str(caso.get('caso_uso') or ''), re.IGNORECASE)
        if otra and otra.group(1) != hu:
            errores.append(f"caso[{i}] es de la HU {otra.group(1)}, no de la {hu}: genera un reporte por HU")
        prioridad = caso.get('prioridad', '')
        if prioridad and prioridad not in PRIORIDADES_VALIDAS:
            errores.append(f"caso[{i}] prioridad '{prioridad}' no es Alta/Media/Baja")
        for img in caso.get('evidencia', []) or []:
            if not os.path.isfile(img):
                errores.append(f"caso[{i}] no existe la imagen de evidencia: {img}")
    return errores


def construir(casos, salida):
    """Construye el libro Excel con las hojas 'Casos de pruebas' y 'Evidencia'."""
    wb = Workbook()

    # Hoja "Casos de pruebas"
    ws_cp = wb.active
    ws_cp.title = 'Casos de pruebas'
    for col, ancho in ANCHOS_CP.items():
        ws_cp.column_dimensions[col].width = ancho
    for j, enc in enumerate(ENCABEZADOS_CP, start=1):
        ws_cp.cell(row=1, column=j, value=enc).font = Font(bold=True)
    for i, caso in enumerate(casos):
        r = 2 + i
        ws_cp.cell(row=r, column=1, value=caso['id'])
        ws_cp.cell(row=r, column=2, value=caso['nombre'])
        ws_cp.cell(row=r, column=3, value=caso.get('caso_uso'))
        ws_cp.cell(row=r, column=4, value=caso.get('prioridad'))
        ws_cp.cell(row=r, column=5, value=caso.get('precondiciones'))
        ws_cp.cell(row=r, column=6, value=caso.get('pasos'))
        ws_cp.cell(row=r, column=7, value=caso.get('esperado'))
        ws_cp.cell(row=r, column=8, value=caso.get('obtenido'))
        ws_cp.cell(row=r, column=9, value=caso.get('estado'))
        for col in (5, 6, 7, 8):
            ws_cp.cell(row=r, column=col).alignment = Alignment(wrap_text=True, vertical='top')

    # Hoja "Evidencia"
    ws_ev = wb.create_sheet('Evidencia')
    ws_ev.column_dimensions['A'].width = 9.88
    ws_ev.column_dimensions['B'].width = 25.0
    row = 1
    for i, caso in enumerate(casos):
        cp_row = 2 + i  # fila del CP en "Casos de pruebas"
        # Fila del caso: enlaces por fórmula + B:Z combinado
        ws_ev.cell(row=row, column=1, value=f"='Casos de pruebas'!A{cp_row}")
        ws_ev.cell(row=row, column=2, value=f"='Casos de pruebas'!B{cp_row}")
        ws_ev.merge_cells(start_row=row, start_column=2, end_row=row, end_column=26)
        row += 1
        # Una fila por captura (B:Z combinado, alto fijo, imagen en B)
        for img_path in caso.get('evidencia', []) or []:
            ws_ev.merge_cells(start_row=row, start_column=2, end_row=row, end_column=26)
            ws_ev.row_dimensions[row].height = ALTURA_EVIDENCIA
            ws_ev.add_image(anclar_imagen(XLImage(img_path), row))
            row += 1
        row += 1  # separador entre casos

    wb.save(salida)
    return salida


def main():
    ap = argparse.ArgumentParser(
        description='Llena el formato de casos de prueba y evidencia por HU (@sinergia-qa-integral).')
    ap.add_argument('--hu', required=True, help='ID de la HU (ej. 66612)')
    ap.add_argument('--casos', required=True, help='ruta a casos.json')
    ap.add_argument('--epica', help='ID de la épica de la HU (subcarpeta Epica-<id>)')
    destino = ap.add_mutually_exclusive_group()
    destino.add_argument('--carpeta', help='carpeta donde guardar los reportes (default: el escritorio)')
    destino.add_argument('--salida', help='archivo .xlsx exacto; ignora --epica y sobrescribe')
    args = ap.parse_args()

    if not re.fullmatch(r'\d+', args.hu):
        print(f"✗ 1: --hu debe ser el número de una sola HU (un reporte por HU): {args.hu}", file=sys.stderr)
        return 1
    if args.epica and not re.fullmatch(r'\d+', args.epica):
        print(f"✗ 1: --epica debe ser el número de la épica: {args.epica}", file=sys.stderr)
        return 1
    if not os.path.isfile(args.casos):
        print(f"✗ 2: no existe el archivo de casos: {args.casos}", file=sys.stderr)
        return 2
    try:
        with open(args.casos, encoding='utf-8') as f:
            casos = json.load(f)
    except json.JSONDecodeError as e:
        print(f"✗ 1: JSON inválido en {args.casos}: {e}", file=sys.stderr)
        return 1
    if not isinstance(casos, list) or not casos:
        print("✗ 2: casos.json debe ser una lista no vacía de casos", file=sys.stderr)
        return 2

    errores = validar_casos(casos, args.hu)
    if errores:
        for e in errores:
            print(f"✗ 2: {e}", file=sys.stderr)
        return 2

    if not args.salida:
        carpeta = os.path.abspath(os.path.expanduser(args.carpeta)) if args.carpeta else escritorio()
        if not carpeta:
            print("✗ 2: no encontré el escritorio: indica la carpeta con --carpeta", file=sys.stderr)
            return 2
        if not os.path.isdir(carpeta):
            print(f"✗ 2: no existe la carpeta: {carpeta}", file=sys.stderr)
            return 2
    try:
        salida = args.salida or ruta_reporte(carpeta, args.epica, args.hu)
        construir(casos, salida)
    except Exception as e:
        print(f"✗ 1: error al construir el Excel: {e}", file=sys.stderr)
        return 1

    print(f"✓ Evidencia generada: {salida} ({len(casos)} casos de prueba)")
    fallos = [c for c in casos if c['estado'] == 'FALLO']
    if fallos:
        print(f"\n⚠ ALERTA: {len(fallos)} caso(s) en FALLO en la HU {args.hu}")
        for c in fallos:
            print(f"  - {c['id']} [{c['prioridad']}] {c['nombre']}")
            print(f"      esperado: {c['esperado']}")
            print(f"      obtenido: {c['obtenido']}")
            print(f"      evidencia: {', '.join(c.get('evidencia') or []) or 'SIN CAPTURA'}")
    return 0


if __name__ == '__main__':
    sys.exit(main())