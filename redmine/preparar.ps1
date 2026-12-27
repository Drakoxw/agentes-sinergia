# preparar.ps1 — Revisa (y con -Instalar, instala con winget) lo que necesitan los agentes. Windows.
#   .\preparar.cmd                    revisa todo
#   .\preparar.cmd -Agente flujo      revisa solo lo de un agente
#   .\preparar.cmd -Instalar          instala lo que falte
#   .\preparar.cmd -Evals             además ejecuta los evals golden (evals\eval.py)
# Salida: 0 = todo listo, 2 = falta algo, 1 = error de uso
param([string]$Agente = '', [switch]$Instalar, [switch]$Evals)
$Agente = $Agente.TrimStart('@')

function Get-Num($texto) { if ("$texto" -match '\d+(\.\d+)*') { return $Matches[0] } }
function Test-Minimo([string]$v, [string]$min) {
  $a = @($v.Split('.') + '0', '0', '0' | Select-Object -First 3); $b = @($min.Split('.') + '0', '0', '0' | Select-Object -First 3)
  return [version]($a -join '.') -ge [version]($b -join '.')
}
function Get-Exe($nombre, $rutas) {
  $c = Get-Command $nombre -CommandType Application -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1
  if ($c) { return $c.Source }
  foreach ($r in $rutas) {
    $f = Get-ChildItem -Path $r -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
    if ($f) { return $f.FullName }
  }
}
function Get-Version($exe, $arg) { if ($exe) { return Get-Num (cmd /c "`"$exe`" $arg 2>&1" | Select-Object -First 1) } }
function Get-Herramienta($nombre, $min) {
  $v = $null; $nota = ''
  switch ($nombre) {
    'node'   { $v = Get-Version (Get-Exe 'node.exe' @("$env:ProgramFiles\nodejs\node.exe")) '--version' }
    'git'    { $v = Get-Version (Get-Exe 'git.exe' @("$env:ProgramFiles\Git\cmd\git.exe")) '--version' }
    'psql'   { $v = Get-Version (Get-Exe 'psql.exe' @("$env:ProgramFiles\PostgreSQL\*\bin\psql.exe")) '--version' }
    'python' { $v = Get-Version (Get-Exe 'python.exe' @("$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe")) '--version' }
    'openpyxl' {
      $py = Get-Exe 'python.exe' @("$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe")
      if ($py) { $r = & $py -c "import importlib.util as u; print('3' if u.find_spec('openpyxl') else '')"; $v = Get-Num $r }
    }
    'chrome' { if (Get-Exe 'chrome.exe' @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe")) { $v = 'instalado' } }
    'libreoffice' { if (Get-Exe 'soffice.exe' @("$env:ProgramFiles\LibreOffice\program\soffice.exe")) { $v = 'instalado' } }
    'java' {
      $v = Get-Version (Get-Exe 'java.exe' @()) '-version'
      if (-not $v -or $v.Split('.')[0] -ne $min) {
        $h = Get-Exe 'java-21.exe' @("$env:ProgramFiles\Eclipse Adoptium\jdk-21*\bin\java.exe", "$env:ProgramFiles\Java\jdk-21*\bin\java.exe", "$env:ProgramFiles\Microsoft\jdk-21*\bin\java.exe")
        if ($h) { $v = Get-Version $h '-version'; $nota = "usa JAVA_HOME=$(Split-Path (Split-Path $h))" }
      }
    }
  }
  return [pscustomobject]@{ version = $v; nota = $nota }
}
$lista = @(Get-Content -Encoding UTF8 (Join-Path $PSScriptRoot 'herramientas.txt') | Where-Object { $_ -and -not $_.StartsWith('#') } | ForEach-Object {
  $c = $_.Split('|'); [pscustomobject]@{ nombre = $c[0]; min = $c[1]; agentes = $c[2].Split(' '); para = $c[3]; winget = $c[8] } })
if ($Agente) {
  $lista = @($lista | Where-Object { $_.agentes -contains $Agente })
  if (-not $lista.Count) { Write-Host "No conozco el agente `"$Agente`"."; exit 1 }
}
function Get-Faltantes {
  foreach ($h in $lista) {
    $d = Get-Herramienta $h.nombre $h.min
    if ($d.version -and ($d.version -eq 'instalado' -or (Test-Minimo $d.version $h.min))) { Write-Host ('OK     {0,-12} {1,-10} {2}' -f $h.nombre, $d.version, $d.nota) }
    else { Write-Host ('FALTA  {0,-12} {1,-10} {2}' -f $h.nombre, $(if ($d.version) { $d.version } else { '-' }), $h.para); $h }
  }
}
$faltan = @(Get-Faltantes)
if ($faltan.Count -and $Instalar) {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Write-Host 'No encontré winget. Instala "Instalador de aplicación" desde Microsoft Store y repite.' }
  else {
    foreach ($h in $faltan) { if ($h.winget -ne '-') { winget install --exact --id $h.winget --accept-package-agreements --accept-source-agreements } }
    $py = Get-Exe 'python.exe' @("$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe")
    if ($py -and ($faltan | Where-Object { $_.nombre -eq 'openpyxl' })) { & $py -m pip install --user openpyxl }
  }
  Write-Host "`nRevisión final (si algo recién instalado sale como FALTA, abre una terminal nueva y repite):"
  $faltan = @(Get-Faltantes)
}
Write-Host ''
$envFile = Join-Path $PSScriptRoot '.env'
if ((Test-Path -LiteralPath $envFile) -and -not (Select-String -LiteralPath $envFile -SimpleMatch 'pega_aqui_tu_api_key' -Quiet)) { Write-Host 'OK     clave de Redmine (.env)' } else { Write-Host 'FALTA  clave de Redmine: ver INSTALACION.md, paso 4' }
if (-not $Agente -or $Agente -in 'hu', 'flujo', 'lider', 'manager', 'dev') {
  if ((Test-Path -LiteralPath $envFile) -and (Select-String -LiteralPath $envFile -SimpleMatch 'DB_HOST=' -Quiet)) { Write-Host 'OK     conexión a la base configurada (compruébala con .\bd.cmd probar)' } else { Write-Host 'FALTA  conexión a la base de desarrollo: ejecuta en tu terminal .\bd.cmd configurar' }
}
# --- Bootstrap del SDK: npm install (pg) + build (+ evals con -Evals) ---
$py = Get-Exe 'python.exe' @("$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe")
$raiz = Split-Path $PSScriptRoot -Parent
if (Get-Command node -ErrorAction SilentlyContinue) {
  if (-not (Test-Path (Join-Path $PSScriptRoot 'node_modules\\pg'))) {
    Write-Host ''
    Write-Host 'Bootstrap: npm install (pg)...'
    Push-Location $PSScriptRoot; npm install --no-audit --no-fund; Pop-Location
  }
}
if ($py -and (Test-Path (Join-Path $raiz 'build.py'))) {
  Write-Host 'Bootstrap: build del SDK...'
  & $py (Join-Path $raiz 'build.py')
}
$evalsFallaron = $false
if ($Evals -and $py -and (Test-Path (Join-Path $raiz 'evals\\eval.py'))) {
  Write-Host 'Bootstrap: evals golden...'
  & $py (Join-Path $raiz 'evals\\eval.py')
  if ($LASTEXITCODE -ne 0) { $evalsFallaron = $true }
}

if ($evalsFallaron) { Write-Host "`nLos evals golden fallaron: ver reports\eval-report.md"; exit 2 }
if ($faltan.Count) { if (-not $Instalar) { Write-Host "`nPara instalar lo que falta: .\preparar.cmd -Instalar" }; exit 2 }
exit 0
