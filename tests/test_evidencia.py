#!/usr/bin/env python3
"""Tests unitarios para qa/llenar_evidencia.py: formato de casos de prueba y evidencia."""
import json
import os
import subprocess
import sys
import tempfile

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(SF, 'src', 'qa', 'llenar_evidencia.py')

from openpyxl import load_workbook
from PIL import Image as PILImage


def _crear_png(ruta, ancho=200, alto=120, color=(70, 130, 180)):
    img = PILImage.new('RGB', (ancho, alto), color)
    img.save(ruta)
    return ruta


def test_happy_path():
    """Dos casos (uno con captura, otro FALLO sin captura) generan el Excel correcto."""
    with tempfile.TemporaryDirectory() as tmp:
        captura = _crear_png(os.path.join(tmp, 'captura.png'))
        casos = [
            {
                'id': 'CP-001', 'nombre': 'Validación de consecutivo',
                'caso_uso': 'US-66612', 'prioridad': 'Alta',
                'precondiciones': '- Usuario con permisos',
                'pasos': '1. Ingresar\n2. Verificar', 'esperado': 'El consecutivo aumenta',
                'obtenido': 'Aumenta correctamente', 'estado': 'PASO',
                'evidencia': [captura],
            },
            {
                'id': 'CP-002', 'nombre': 'Campo fecha en zona horaria',
                'prioridad': 'Media', 'precondiciones': '- Registro existente',
                'pasos': '1. Crear registro', 'esperado': 'Fecha local',
                'obtenido': 'ERROR: guarda en UTC', 'estado': 'FALLO',
            },
        ]
        casos_path = os.path.join(tmp, 'casos.json')
        with open(casos_path, 'w', encoding='utf-8') as f:
            json.dump(casos, f, ensure_ascii=False)
        salida = os.path.join(tmp, 'out.xlsx')

        r = subprocess.run([sys.executable, SCRIPT, '--hu', '66612',
                            '--casos', casos_path, '--salida', salida],
                           capture_output=True, text=True)
        assert r.returncode == 0, f"exit esperado 0, obtenido {r.returncode}: {r.stderr}"
        assert os.path.isfile(salida), "no se generó el .xlsx"

        wb = load_workbook(salida)
        assert 'Casos de pruebas' in wb.sheetnames, "falta hoja Casos de pruebas"
        assert 'Evidencia' in wb.sheetnames, "falta hoja Evidencia"

        ws_cp = wb['Casos de pruebas']
        encabezados = [ws_cp.cell(row=1, column=j).value for j in range(1, 10)]
        assert encabezados == ['ID', 'Nombre del Caso de Prueba', 'Caso de Uso Asociado',
                               'Prioridad', 'Precondiciones', 'Pasos de Prueba',
                               'Resultado esperado', 'Resultado Obtenido', 'PASO/FALLO'], encabezados
        assert ws_cp.cell(row=2, column=1).value == 'CP-001'
        assert ws_cp.cell(row=2, column=9).value == 'PASO'
        assert ws_cp.cell(row=3, column=1).value == 'CP-002'
        assert ws_cp.cell(row=3, column=9).value == 'FALLO'

        ws_ev = wb['Evidencia']
        # Fila 1: enlaces por fórmula al CP-001
        assert ws_ev.cell(row=1, column=1).value == "='Casos de pruebas'!A2"
        assert ws_ev.cell(row=1, column=2).value == "='Casos de pruebas'!B2"
        # Debe haber al menos una imagen incrustada (la captura del CP-001)
        assert len(ws_ev._images) >= 1, "no se incrustó la captura de evidencia"


def _caso(**extra):
    return {'id': 'CP-001', 'nombre': 'Guardar', 'prioridad': 'Alta', 'precondiciones': '-',
            'pasos': '1. x', 'esperado': 'guarda', 'obtenido': 'guarda', 'estado': 'PASO', **extra}


def _correr(tmp, hu, casos):
    casos_path = os.path.join(tmp, 'casos.json')
    with open(casos_path, 'w', encoding='utf-8') as f:
        json.dump(casos, f, ensure_ascii=False)
    salida = os.path.join(tmp, 'out.xlsx')
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
    r = subprocess.run([sys.executable, SCRIPT, '--hu', hu, '--casos', casos_path, '--salida', salida],
                       capture_output=True, text=True, encoding='utf-8', env=env)
    return r, salida


def test_medidas_evidencia():
    """Filas de 10 cm e imágenes de hasta 17 x 10 cm, sin deformar ni salirse de la fila."""
    cm = 360000  # EMU por cm
    with tempfile.TemporaryDirectory() as tmp:
        medidas = [(1700, 1000), (1920, 1080), (400, 800), (170, 100)]
        rutas = [_crear_png(os.path.join(tmp, f'{i}.png'), *m) for i, m in enumerate(medidas)]
        r, salida = _correr(tmp, '66612', [_caso(evidencia=rutas)])
        assert r.returncode == 0, r.stderr
        ws = load_workbook(salida)['Evidencia']
        assert len(ws._images) == len(medidas)
        for img, (ancho, alto) in zip(ws._images, medidas):
            fila = img.anchor._from.row + 1
            alto_fila = ws.row_dimensions[fila].height / 72 * 2.54
            assert abs(alto_fila - 10) < 0.01, f"alto de fila: {alto_fila} cm"
            w, h = img.anchor.ext.width / cm, img.anchor.ext.height / cm
            assert w <= 17.001 and h <= 10.001, f"imagen de {w} x {h} cm"
            assert abs(w - 17) < 0.001 or abs(h - 10) < 0.001, "la imagen no aprovecha el espacio"
            assert abs(w / h - ancho / alto) < 0.001, "la imagen quedó deformada"
        assert abs(ws._images[0].anchor.ext.width / cm - 17) < 0.001
        assert abs(ws._images[0].anchor.ext.height / cm - 10) < 0.001


def test_alerta_de_fallos():
    """La alerta aparece solo si hay casos en FALLO."""
    with tempfile.TemporaryDirectory() as tmp:
        r, _ = _correr(tmp, '66612', [_caso(), _caso(id='CP-002', estado='FALLO', obtenido='error 500')])
        assert r.returncode == 0, r.stderr
        assert 'ALERTA: 1 caso(s) en FALLO' in r.stdout and 'CP-002' in r.stdout and 'error 500' in r.stdout
        assert 'CP-001' not in r.stdout
        r, _ = _correr(tmp, '66612', [_caso()])
        assert 'ALERTA' not in r.stdout


def test_un_reporte_por_hu():
    """No se mezclan casos de otra HU ni se aceptan varias HU en --hu."""
    with tempfile.TemporaryDirectory() as tmp:
        r, salida = _correr(tmp, '66612', [_caso(caso_uso='US-66612'), _caso(caso_uso='US-70000')])
        assert r.returncode == 2 and '70000' in r.stderr, r.stderr
        assert not os.path.exists(salida)
        r, _ = _correr(tmp, '66612,70000', [_caso()])
        assert r.returncode == 1, r.stderr


def _correr_en(tmp, *extra, env=None):
    casos_path = os.path.join(tmp, 'casos.json')
    with open(casos_path, 'w', encoding='utf-8') as f:
        json.dump([_caso()], f, ensure_ascii=False)
    return subprocess.run([sys.executable, SCRIPT, '--casos', casos_path, *extra], capture_output=True,
                          text=True, encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **(env or {})})


def test_carpeta_y_orden_por_epica():
    """Los reportes van a la carpeta elegida, por épica, y no se sobrescriben."""
    with tempfile.TemporaryDirectory() as tmp:
        destino = os.path.join(tmp, 'Mis reportes')
        r = _correr_en(tmp, '--hu', '1', '--carpeta', destino)
        assert r.returncode == 2 and 'no existe la carpeta' in r.stderr, r.stderr
        os.mkdir(destino)
        for args in (['--hu', '1', '--epica', '50'], ['--hu', '2', '--epica', '50'],
                     ['--hu', '3', '--epica', '60'], ['--hu', '4'], ['--hu', '1', '--epica', '50']):
            r = _correr_en(tmp, *args, '--carpeta', destino)
            assert r.returncode == 0, r.stderr
        hay = {os.path.relpath(os.path.join(c, a), destino).replace(os.sep, '/')
               for c, _, archivos in os.walk(destino) for a in archivos}
        n = '_Casos_de_uso_y_prueba_'
        assert hay == {f'Epica-50/{n}1.xlsx', f'Epica-50/{n}1_2.xlsx', f'Epica-50/{n}2.xlsx',
                       f'Epica-60/{n}3.xlsx', f'Sin-epica/{n}4.xlsx'}, hay
        assert _correr_en(tmp, '--hu', '1', '--epica', '../x', '--carpeta', destino).returncode == 1


def test_escritorio_por_defecto():
    """Sin --carpeta usa el escritorio del usuario (aquí, una carpeta personal simulada)."""
    if not sys.platform.startswith('linux'):
        print('○ Test saltado: simula el escritorio de Linux')
        return
    with tempfile.TemporaryDirectory() as tmp:
        env = {'HOME': tmp, 'XDG_CONFIG_HOME': os.path.join(tmp, '.config'), 'PYTHONPATH': os.pathsep.join(p for p in sys.path if p)}
        r = _correr_en(tmp, '--hu', '1', env=env)
        assert r.returncode == 2 and '--carpeta' in r.stderr, r.stderr
        os.mkdir(os.path.join(tmp, 'Escritorio'))
        r = _correr_en(tmp, '--hu', '1', '--epica', '50', env=env)
        assert r.returncode == 0, r.stderr
        assert os.path.isfile(os.path.join(tmp, 'Escritorio', 'Epica-50', '_Casos_de_uso_y_prueba_1.xlsx'))


def test_imagen_faltante_exit_2():
    """Una evidencia que no existe sale con código 2."""
    with tempfile.TemporaryDirectory() as tmp:
        casos = [{'id': 'CP-001', 'nombre': 'x', 'prioridad': 'Alta',
                  'precondiciones': '-', 'pasos': '1. x', 'esperado': 'y',
                  'obtenido': 'z', 'estado': 'PASO',
                  'evidencia': [os.path.join(tmp, 'no-existe.png')]}]
        casos_path = os.path.join(tmp, 'casos.json')
        with open(casos_path, 'w', encoding='utf-8') as f:
            json.dump(casos, f, ensure_ascii=False)
        r = subprocess.run([sys.executable, SCRIPT, '--hu', '1',
                            '--casos', casos_path], capture_output=True, text=True)
        assert r.returncode == 2, f"exit esperado 2, obtenido {r.returncode}"


def test_json_invalido_exit_1():
    """Un JSON inválido sale con código 1."""
    with tempfile.TemporaryDirectory() as tmp:
        casos_path = os.path.join(tmp, 'casos.json')
        with open(casos_path, 'w', encoding='utf-8') as f:
            f.write('{no es json')
        r = subprocess.run([sys.executable, SCRIPT, '--hu', '1',
                            '--casos', casos_path], capture_output=True, text=True)
        assert r.returncode == 1, f"exit esperado 1, obtenido {r.returncode}"


def test_campo_faltante_exit_2():
    """Un caso sin campo requerido sale con código 2."""
    with tempfile.TemporaryDirectory() as tmp:
        casos = [{'id': 'CP-001', 'nombre': 'x'}]  # faltan prioridad, pasos, etc.
        casos_path = os.path.join(tmp, 'casos.json')
        with open(casos_path, 'w', encoding='utf-8') as f:
            json.dump(casos, f, ensure_ascii=False)
        r = subprocess.run([sys.executable, SCRIPT, '--hu', '1',
                            '--casos', casos_path], capture_output=True, text=True)
        assert r.returncode == 2, f"exit esperado 2, obtenido {r.returncode}"


if __name__ == '__main__':
    test_happy_path()
    test_medidas_evidencia()
    test_alerta_de_fallos()
    test_un_reporte_por_hu()
    test_carpeta_y_orden_por_epica()
    test_escritorio_por_defecto()
    test_imagen_faltante_exit_2()
    test_json_invalido_exit_1()
    test_campo_faltante_exit_2()
    print('✓ Todos los tests de evidencia pasaron')