#!/bin/sh
# lanzar.sh — Busca Node en Linux y macOS (también si se instaló con nvm) y ejecuta un script de esta carpeta.
# Lo usan redmine.sh, abrir-panel.sh y abrir-panel.command.
dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
script=$1
shift
if ! command -v node >/dev/null 2>&1; then
  PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.volta/bin"
  for n in "${NVM_DIR:-$HOME/.nvm}"/versions/node/*/bin; do
    [ -x "$n/node" ] && PATH="$n:$PATH"
  done
  export PATH
fi
if ! command -v node >/dev/null 2>&1; then
  echo "No encontré Node. Instala la versión LTS desde https://nodejs.org y vuelve a intentarlo." >&2
  exit 1
fi
exec node "$dir/$script" "$@"
