#!/usr/bin/env python3
"""Notifica bugs/hallazgos de QA a Google Chat mediante el webhook del kit.

La URL del webhook (con key y token) vive en <kit>/redmine/.env como CHAT_WEBHOOK_URL
(ignorada por git) o en la variable de entorno CHAT_WEBHOOK_URL. Nunca escribas la
URL en mensajes, bugs de Redmine ni archivos versionados.

Uso desde la raiz del kit:
  python src/qa/notificar_chat.py --hu 76659 --epica 76644 --veredicto BLOQUEO \
      --texto "CP-004 FALLO: ..." [--seco]

  --seco: valida la configuracion y arma el mensaje sin enviarlo.
"""

import argparse
import json
import os
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

RAIZ_KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_CHAT = os.path.join(RAIZ_KIT, 'redmine', '.env')


def cargar_webhook() -> str:
    """Shell tiene prioridad sobre redmine/.env (convencion del kit)."""
    url = os.environ.get('CHAT_WEBHOOK_URL', '').strip()
    if not url and os.path.exists(ENV_CHAT):
        with open(ENV_CHAT, encoding='utf-8') as f:
            for linea in f:
                linea = linea.strip()
                if linea.startswith('CHAT_WEBHOOK_URL='):
                    url = linea.split('=', 1)[1].strip().strip('"').strip("'")
                    break
    if not url:
        print(
            'error: CHAT_WEBHOOK_URL no definida. Crea redmine/.env con '
            'CHAT_WEBHOOK_URL=<url del webhook> (ignorado por git).',
            file=sys.stderr,
        )
        sys.exit(2)
    return url


def construir_mensaje(args: argparse.Namespace) -> str:
    lineas = []
    if args.hu:
        encabezado = f'🔔 @sinergia-qa-integral — HU {args.hu}'
        if args.epica:
            encabezado += f' (épica {args.epica})'
        if args.veredicto:
            encabezado += f' — {args.veredicto}'
        lineas.append(encabezado)
    if args.texto:
        lineas.append(args.texto)
    if not lineas:
        print('error: indica --texto (o --hu/--epica/--veredicto).', file=sys.stderr)
        sys.exit(2)
    return '\n'.join(lineas)


def enviar(url: str, texto: str) -> int:
    payload = json.dumps({'text': texto}).encode('utf-8')
    try:
        req = urllib.request.Request(
            url, data=payload, headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status
    except urllib.error.URLError as e:
        # Respaldo: curl usa el almacen de certificados del sistema (Windows).
        # Util cuando el OpenSSL del interprete no reconoce la CA emisora.
        if not isinstance(getattr(e, 'reason', None), ssl.SSLCertVerificationError):
            raise
        proc = subprocess.run(
            [
                'curl', '-s', '-o', os.devnull, '-w', '%{http_code}',
                '-X', 'POST', url,
                '-H', 'Content-Type: application/json', '-d', '@-',
            ],
            input=payload, capture_output=True, timeout=30,
        )
        codigo = proc.stdout.decode('utf-8', errors='replace').strip()
        if proc.returncode != 0 or not codigo.isdigit():
            stderr = proc.stderr.decode('utf-8', errors='replace').strip()
            raise RuntimeError(f'curl fallo (rc={proc.returncode}): {stderr}') from e
        return int(codigo)


def main() -> None:
    parser = argparse.ArgumentParser(description='Notifica bugs de QA a Google Chat.')
    parser.add_argument('--hu', help='Numero de HU del reporte')
    parser.add_argument('--epica', help='Numero de epica padre')
    parser.add_argument(
        '--veredicto',
        choices=['VISTO_BUENO', 'BLOQUEO', 'HALLAZGOS'],
        help='Veredicto de la HU (BLOQUEO si hay CP en FALLO)',
    )
    parser.add_argument('--texto', help='Cuerpo del mensaje: que bugs/hallazgos se encontraron')
    parser.add_argument(
        '--seco', action='store_true', help='Valida la configuracion sin enviar'
    )
    args = parser.parse_args()

    url = cargar_webhook()
    texto = construir_mensaje(args)
    if args.seco:
        print(f'configuracion OK: webhook presente, mensaje listo ({len(texto)} caracteres)')
        return
    estado = enviar(url, texto)
    print(f'Notificacion enviada a Google Chat (HTTP {estado}).')


if __name__ == '__main__':
    main()