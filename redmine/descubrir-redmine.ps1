<#
  descubrir-redmine.ps1  —  SOLO LECTURA. No crea ni modifica nada en Redmine.

  Consulta la API REST de Redmine y guarda las respuestas en .\descubrimiento\
  para saber qué significan los campos del formulario (tracker 21, campos 40-74,
  estados, actividades de tiempo, sprints).

  Uso (PowerShell, desde esta carpeta):
    .\descubrir-redmine.ps1 -BaseUrl "https://TU-REDMINE" -HuId 78432 -TareaEjemplo 78417

  La API key se lee del archivo .env (REDMINE_API_KEY=...) o de la variable de entorno REDMINE_API_KEY.
  Si no existe, el script la pide en pantalla (no se muestra ni se guarda).
  La API key NUNCA se escribe en los archivos de salida.
#>
param(
  [Parameter(Mandatory = $true)] [string]$BaseUrl,
  [int]$HuId = 78432,
  [int]$TareaEjemplo = 78417
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

. (Join-Path $PSScriptRoot 'cargar-api-key.ps1')
$key = Get-RedmineApiKey

$BaseUrl = $BaseUrl.TrimEnd('/')
$out = Join-Path $PSScriptRoot 'descubrimiento'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$headers = @{ 'X-Redmine-API-Key' = $key }
$utf8 = New-Object System.Text.UTF8Encoding($false)
$resumen = @()

function Get-Redmine([string]$nombre, [string]$ruta) {
  $archivo = Join-Path $out "$nombre.json"
  try {
    $r = Invoke-WebRequest -Uri ($BaseUrl + $ruta) -Headers $headers -UseBasicParsing
    $texto = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    $json = $texto | ConvertFrom-Json
    # Nunca guardar la API key (users/current la devuelve)
    if ($json.user -and $json.user.PSObject.Properties['api_key']) {
      $json.user.PSObject.Properties.Remove('api_key')
    }
    [IO.File]::WriteAllText($archivo, ($json | ConvertTo-Json -Depth 20), $utf8)
    $script:resumen += "OK    $nombre  ($ruta)"
    return $json
  } catch {
    $code = $null
    if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
    $script:resumen += "FALLO $nombre  ($ruta)  HTTP $code"
    return $null
  }
}

$yo = Get-Redmine 'usuario_actual' '/users/current.json?include=memberships'
$hu = Get-Redmine 'hu' "/issues/$HuId.json?include=children,relations,journals"
Get-Redmine 'tarea_ejemplo' "/issues/$TareaEjemplo.json?include=children,relations" | Out-Null
Get-Redmine 'tiempos_tarea_ejemplo' "/time_entries.json?issue_id=$TareaEjemplo&limit=10" | Out-Null
Get-Redmine 'trackers' '/trackers.json' | Out-Null
Get-Redmine 'estados' '/issue_statuses.json' | Out-Null
Get-Redmine 'prioridades' '/enumerations/issue_priorities.json' | Out-Null
Get-Redmine 'actividades_tiempo' '/enumerations/time_entry_activities.json' | Out-Null
Get-Redmine 'campos_personalizados' '/custom_fields.json' | Out-Null   # suele requerir admin; si falla no pasa nada

if ($hu -and $hu.issue.project) {
  $pid_ = $hu.issue.project.id
  Get-Redmine 'proyecto' "/projects/$pid_.json?include=trackers,issue_categories,enabled_modules,issue_custom_fields" | Out-Null
  Get-Redmine 'miembros_proyecto' "/projects/$pid_/memberships.json?limit=100" | Out-Null
  Get-Redmine 'versiones_proyecto' "/projects/$pid_/versions.json" | Out-Null
  Get-Redmine 'sprints_agile' "/projects/$pid_/agile_sprints.json" | Out-Null   # depende del plugin; puede no existir
  if ($yo) {
    Get-Redmine 'mis_tareas_abiertas' "/issues.json?assigned_to_id=me&status_id=open&limit=50" | Out-Null
  }
}

$resumen | Set-Content -Path (Join-Path $out '_resumen.txt') -Encoding UTF8
Write-Host ''
$resumen | ForEach-Object { Write-Host $_ }
Write-Host ''
Write-Host "Listo. Archivos en: $out"
