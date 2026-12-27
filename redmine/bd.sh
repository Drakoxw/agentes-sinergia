#!/bin/sh
# Linux y macOS: ./bd.sh probar
exec sh "$(dirname -- "$0")/lanzar.sh" bd.mjs "$@"
