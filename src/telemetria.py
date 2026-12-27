"""Telemetría del SDK: registra entradas en logs/telemetry.json (sin dependencias).

Cada entrada lleva timestamp, tipo (build/eval/bootstrap), versión (de
package.json raíz) y los datos propios de la operación. Append-only.
"""
import os
import json
import datetime

SF = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = os.path.join(SF, 'logs')


def cargar_version():
    """Lee la versión semver de package.json raíz; '0.0.0' si no existe."""
    pkg = os.path.join(SF, 'package.json')
    if os.path.exists(pkg):
        with open(pkg, encoding='utf-8') as f:
            try:
                return json.load(f).get('version', '0.0.0')
            except json.JSONDecodeError:
                return '0.0.0'
    return '0.0.0'


def registrar(tipo, datos):
    """Agrega una entrada de telemetría. tipo: 'build' | 'eval' | 'bootstrap'.

    Devuelve la entrada registrada.
    """
    os.makedirs(LOGS, exist_ok=True)
    ruta = os.path.join(LOGS, 'telemetry.json')
    entrada = {
        'timestamp': datetime.datetime.now().isoformat(timespec='seconds'),
        'tipo': tipo,
        'version': cargar_version(),
    }
    entrada.update(datos)

    lista = []
    if os.path.exists(ruta):
        with open(ruta, encoding='utf-8') as f:
            try:
                lista = json.load(f)
                if not isinstance(lista, list):
                    lista = []
            except json.JSONDecodeError:
                lista = []
    lista.append(entrada)

    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(lista, f, indent=2, ensure_ascii=False)
    return entrada
