<#
  cargar-api-key.ps1 — Lee la API key de Redmine. Lo usan redmine.ps1, panel.ps1 y descubrir-redmine.ps1.

  Orden:
    1. Variable de entorno REDMINE_API_KEY (si alguien ya la configuró con setx).
    2. Archivo .env en esta misma carpeta, con la línea  REDMINE_API_KEY=tu_clave

  Si no la encuentra, crea el .env vacío, explica de dónde sacar la clave y se detiene.
  La clave nunca se escribe en otros archivos ni se muestra en pantalla.
#>

function Get-RedmineApiKey {
  param([string]$Carpeta = $PSScriptRoot)

  $marcador = 'pega_aqui_tu_api_key'
  $envPath  = Join-Path $Carpeta '.env'

  $key = $env:REDMINE_API_KEY

  if (-not $key -and (Test-Path -LiteralPath $envPath)) {
    foreach ($linea in [IO.File]::ReadAllLines($envPath)) {
      $l = $linea.Trim()
      if (-not $l -or $l.StartsWith('#')) { continue }
      if ($l -match '^\s*(export\s+)?REDMINE_API_KEY\s*=\s*(.*)$') {
        $key = $Matches[2].Trim().Trim('"').Trim("'")
      }
    }
  }

  if ($key -eq $marcador) { $key = $null }

  if (-not $key) {
    if (-not (Test-Path -LiteralPath $envPath)) {
      $plantilla = "# Clave de acceso API de Redmine. Es personal: no la compartas ni la subas al repo.`r`n" +
                   "# Dónde sacarla: https://redmine.aleerp.com/my/account -> Clave de acceso API -> Mostrar`r`n" +
                   "REDMINE_API_KEY=$marcador`r`n"
      [IO.File]::WriteAllText($envPath, $plantilla, (New-Object System.Text.UTF8Encoding($false)))
    }
    Write-Host ''
    Write-Host 'No encontré tu API key de Redmine.' -ForegroundColor Yellow
    Write-Host ''
    Write-Host '  1. Entra a https://redmine.aleerp.com/my/account (Mi cuenta).'
    Write-Host '  2. En la columna derecha, busca "Clave de acceso API" y pulsa "Mostrar".'
    Write-Host '     Si no aparece, pulsa "Restablecer" para generarla.'
    Write-Host '  3. Copia la clave (40 caracteres) y pégala en este archivo, en lugar de pega_aqui_tu_api_key:'
    Write-Host "       $envPath" -ForegroundColor Cyan
    Write-Host '     Debe quedar así:  REDMINE_API_KEY=0123456789abcdef...'
    Write-Host '  4. Guarda el archivo y vuelve a ejecutar el comando.'
    Write-Host ''
    Write-Host 'La clave equivale a tu usuario: no la pegues en el chat ni la compartas.' -ForegroundColor DarkGray
    exit 1
  }

  if ($key -notmatch '^[0-9a-fA-F]{40}$') {
    Write-Host 'Aviso: la API key no tiene el formato esperado (40 caracteres hexadecimales). Revisa el .env si Redmine responde 401.' -ForegroundColor Yellow
  }
  return $key
}
