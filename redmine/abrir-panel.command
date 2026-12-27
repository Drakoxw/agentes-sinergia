#!/bin/sh
# macOS: doble clic en Finder para abrir el panel de tiempos
exec sh "$(dirname -- "$0")/lanzar.sh" panel.mjs "$@"
