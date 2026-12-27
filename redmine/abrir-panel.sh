#!/bin/sh
# Linux y macOS: abre el panel de tiempos
exec sh "$(dirname -- "$0")/lanzar.sh" panel.mjs "$@"
