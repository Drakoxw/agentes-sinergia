#!/bin/sh
# Linux y macOS: ./redmine.sh yo
exec sh "$(dirname -- "$0")/lanzar.sh" redmine.mjs "$@"
