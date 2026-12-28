#!/bin/sh
# preparar.sh — Revisa (y con --instalar, instala) lo que necesitan los agentes. Linux y macOS.
#   ./preparar.sh                       revisa todo
#   ./preparar.sh --agente flujo        revisa solo lo de un agente (hu, flujo, lider, manager, dev, qa, uiux, sec, auditor, registro)
#   ./preparar.sh --instalar            instala lo que falte; puede pedir tu contraseña de administrador
#   ./preparar.sh --evals               además ejecuta los evals golden (evals/eval.py)
# Salida: 0 = todo listo · 2 = falta algo o evals fallaron · 1 = error de uso
dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
agente= instalar= evals=0
while [ $# -gt 0 ]; do
  case $1 in
    --instalar) instalar=1 ;;
    --evals) evals=1 ;;
    --agente) shift; agente=${1#@} ;;
    *) sed -n '2,7s/^# \{0,1\}//p' "$0"; exit 1 ;;
  esac
  shift
done
if [ -n "$agente" ] && ! grep -v '^#' "$dir/herramientas.txt" | cut -d'|' -f3 | grep -qw -- "$agente"; then
  echo "No conozco el agente \"$agente\"." >&2; exit 1
fi
mac=; [ "$(uname -s)" = Darwin ] && mac=1

# Node instalado con nvm, aunque la terminal no lo haya cargado
command -v node >/dev/null 2>&1 || for n in "${NVM_DIR:-$HOME/.nvm}"/versions/node/*/bin; do [ -x "$n/node" ] && PATH="$n:$PATH"; done
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/opt/homebrew/opt/libpq/bin:/usr/local/opt/libpq/bin"
export PATH

num() { sed -n 's/[^0-9]*\([0-9][0-9.]*\).*/\1/p' | head -n 1; }
version_java() { "$1/bin/java" -version 2>&1 | num; }
# minimo <versión> <mínimo>
minimo() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -t. -k1,1n -k2,2n -k3,3n | head -n 1)" = "$2" ]; }

# detectar <nombre>: deja la versión en $v y una nota en $nota
detectar() {
  v= nota=
  case $1 in
    node) v=$(node --version 2>/dev/null | num) ;;
    git) v=$(git --version 2>/dev/null | num) ;;
    psql) v=$(psql --version 2>/dev/null | num) ;;
    python)
      for p in python3 python py; do
        command -v "$p" >/dev/null 2>&1 && { v=$("$p" --version 2>/dev/null | num); [ -n "$v" ] && break; }
      done ;;
    openpyxl)
      for p in python3 python py; do
        command -v "$p" >/dev/null 2>&1 && { v=$("$p" -c 'import openpyxl; print(openpyxl.__version__)' 2>/dev/null); [ -n "$v" ] && break; }
      done ;;
    libreoffice)
      for b in soffice libreoffice /Applications/LibreOffice.app/Contents/MacOS/soffice; do
        command -v "$b" >/dev/null 2>&1 && { v=instalado; break; }
      done ;;
    chrome)
      for b in "$CHROME_BIN" google-chrome google-chrome-stable chromium chromium-browser "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; do
        [ -n "$b" ] && command -v "$b" >/dev/null 2>&1 && { v=instalado; [ -n "$CHROME_BIN" ] || case $b in google-chrome*|/App*) ;; *) nota="usa CHROME_BIN=$(command -v "$b")" ;; esac; break; }
      done ;;
    java)
      p=$(java -version 2>&1 | grep -i version | num)
      # Mejor la misma versión mayor que piden los repos; una más nueva puede romper Lombok
      [ "${p%%.*}" = "$2" ] && { v=$p; return; }
      for h in "$HOME"/.sdkman/candidates/java/21* /usr/lib/jvm/*21* /Library/Java/JavaVirtualMachines/*21*/Contents/Home /opt/homebrew/opt/openjdk@21 "$JAVA_HOME"; do
        [ -n "$h" ] && [ -x "$h/bin/java" ] || continue
        p2=$(version_java "$h")
        if minimo "$p2" "$2"; then v=$p2; nota="usa JAVA_HOME=\"$h\" (el PATH tiene ${p:-ninguna})"; return; fi
      done
      v=$p ;;
  esac
}

gestor=
if [ -n "$mac" ]; then command -v brew >/dev/null 2>&1 && gestor=brew
else for g in apt-get dnf pacman; do command -v $g >/dev/null 2>&1 && { gestor=$g; break; }; done; fi

revisar() {
  faltan= paquetes=
  while IFS='|' read -r nombre min agentes para apt dnf pacman brew _; do
    case $nombre in ''|'#'*) continue ;; esac
    [ -z "$agente" ] || case " $agentes " in *" $agente "*) ;; *) continue ;; esac
    detectar "$nombre" "$min"
    if [ -n "$v" ] && { [ "$v" = instalado ] || minimo "$v" "$min"; }; then
      printf 'OK     %-12s %-10s %s\n' "$nombre" "$v" "$nota"
    else
      printf 'FALTA  %-12s %-10s %s\n' "$nombre" "${v:-—}" "$para$([ "$min" = 0 ] || echo " (mínimo $min)")"
      faltan="$faltan $nombre"
      case $gestor in apt-get) q=$apt ;; dnf) q=$dnf ;; pacman) q=$pacman ;; brew) q=$brew ;; *) q=- ;; esac
      paquetes="$paquetes$nombre|$q
"
    fi
  done < "$dir/herramientas.txt"
}

revisar

if [ -n "$faltan" ] && [ -n "$instalar" ]; then
  echo
  del_sistema=
  # Primero lo que se instala sin administrador; al final, un solo comando del sistema
  while IFS='|' read -r nombre q; do
    [ -n "$nombre" ] || continue
    if [ "$nombre" = node ] && [ -s "${NVM_DIR:-$HOME/.nvm}/nvm.sh" ] && command -v bash >/dev/null 2>&1; then
      bash -c '. "${NVM_DIR:-$HOME/.nvm}/nvm.sh" && nvm install 22 && nvm alias default 22' </dev/null
    elif [ "$nombre" = java ] && [ -s "$HOME/.sdkman/bin/sdkman-init.sh" ] && command -v bash >/dev/null 2>&1; then
      # "n": no cambia tu Java por defecto
      echo n | bash -c '. "$HOME/.sdkman/bin/sdkman-init.sh" && sdk install java 21.0.9-tem'
    elif [ "$nombre" = openpyxl ] && [ -n "$mac" ]; then
      python3 -m pip install --user openpyxl </dev/null || python3 -m pip install --user --break-system-packages openpyxl </dev/null
    elif [ "$nombre" = node ] && [ "$q" = - ]; then
      echo "node: instala la versión LTS desde https://nodejs.org o con nvm (https://github.com/nvm-sh/nvm)."
    elif [ "$gestor" = brew ] && [ "$q" != - ]; then
      # $q sin comillas: puede llevar --cask
      brew install $q </dev/null
    elif [ "$q" != - ]; then
      [ "$gestor" = apt-get ] && [ "$q" = chromium ] && grep -qi ubuntu /etc/os-release 2>/dev/null && q=chromium-browser
      del_sistema="$del_sistema $q"
    else
      echo "$nombre: instálalo a mano$([ -n "$mac" ] && [ -z "$gestor" ] && echo ' o instala Homebrew (https://brew.sh) y repite')."
    fi
  done <<FIN
$paquetes
FIN
  if [ -n "$del_sistema" ]; then
    case $gestor in
      apt-get) cmd="apt-get update && apt-get install -y$del_sistema" ;;
      dnf) cmd="dnf install -y$del_sistema" ;;
      pacman) cmd="pacman -S --needed --noconfirm$del_sistema" ;;
    esac
    if [ "$(id -u)" = 0 ]; then sh -c "$cmd"
    elif sudo -n true 2>/dev/null || [ -t 0 ]; then
      echo "Se instalará con permisos de administrador:$del_sistema"
      sudo sh -c "$cmd"
    else
      echo "Hace falta tu contraseña de administrador. Ejecuta tú en una terminal:"
      echo "  sudo sh -c '$cmd'"
    fi
  fi
  echo; echo "Revisión final:"; revisar
fi

echo
[ -f "$dir/.env" ] && ! grep -q pega_aqui_tu_api_key "$dir/.env" && echo "OK     clave de Redmine (.env)" || echo "FALTA  clave de Redmine: ver INSTALACION.md, paso 4"
case "${agente:-flujo}" in hu|flujo|lider|manager|dev)
  if [ -f "$dir/.env" ] && grep -qs '^DB_HOST=' "$dir/.env"; then echo "OK     conexión a la base configurada (compruébala con ./bd.sh probar)"
  else echo "FALTA  conexión a la base de desarrollo: ejecuta en tu terminal ./bd.sh configurar"; fi ;;
esac

# --- Bootstrap del SDK: npm install (pg) + build (+ evals con --evals) ---
# Candidatos: los del PATH y, en Windows, instalaciones reales
# (los shims de WindowsApps están en el PATH pero no pueden correr scripts)
candidatos=
for p in python3 python py; do
  command -v "$p" >/dev/null 2>&1 && candidatos="$candidatos $p"
done
for d in /c/Python3*/python.exe "$HOME"/AppData/Local/Programs/Python/Python3*/python.exe; do
  [ -x "$d" ] && candidatos="$candidatos $d"
done
raiz=$(CDPATH= cd -- "$dir/.." && pwd) || raiz=
if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
  if [ ! -d "$dir/node_modules/pg" ]; then
    echo
    echo "Bootstrap: npm install (pg)..."
    (cd "$dir" && npm install --no-audit --no-fund) || echo "FALTA  npm install pg"
  fi
fi
# correr_py <script>: prueba cada candidato; 126/101 = no pudo crear el proceso, pasa al siguiente
correr_py() {
  for p in $candidatos; do
    "$p" "$1"
    rc=$?
    [ "$rc" = 126 ] || [ "$rc" = 101 ] || return "$rc"
  done
  return 127
}
if [ -n "$candidatos" ] && [ -n "$raiz" ] && [ -f "$raiz/build.py" ]; then
  echo "Bootstrap: build del SDK..."
  (cd "$raiz" && correr_py build.py); rc=$?
  case $rc in
    0) ;;
    126|101|127) echo "FALTA  build.py (ningún Python pudo correrlo)" ;;
    *) echo "FALTA  build.py (exit $rc)" ;;
  esac
fi
evals_fallaron=
if [ "$evals" = 1 ] && [ -n "$candidatos" ] && [ -n "$raiz" ] && [ -f "$raiz/evals/eval.py" ]; then
  echo "Bootstrap: evals golden..."
  (cd "$raiz" && correr_py evals/eval.py); rc=$?
  case $rc in
    0) ;;
    126|101|127) echo "FALTA  evals (ningún Python pudo correrlos)" ;;
    *) evals_fallaron=1 ;;
  esac
fi

if [ -n "$evals_fallaron" ]; then
  echo
  echo "Los evals golden fallaron: ver reports/eval-report.md"
  exit 2
fi
[ -z "$faltan" ] && exit 0
[ -n "$instalar" ] || printf '\nPara instalar lo que falta: ./preparar.sh%s --instalar\n' "${agente:+ --agente $agente}"
exit 2
