<#
  redmine.ps1 — Herramienta para la API REST de Redmine (redmine.aleerp.com)
  Sirve para cualquier usuario: trabaja siempre como el dueño de la API key.

  Acciones:
    yo                        Muestra el usuario dueño de la API key
    mis-tareas                Tareas abiertas asignadas a ti (vista HTML)
    tiempos-dia [yyyy-MM-dd]  Lo que ya registraste ese día (vista HTML; por defecto hoy)
    leer-hu <id>              Descarga una HU, sus tareas hijas y sus bloqueos a .\hu\<id>.md y .json,
                              y deja en .\hu\<id>-listas.sql las consultas para verificar sus listas
    sprints [proyecto]        Sprints Agile del proyecto
    crear-tareas <archivo>    Crea tareas hijas desde un JSON de .\pendientes\
    registrar-tiempos <arch>  Registra tiempos desde un JSON de .\pendientes\
                              Cada fila trae issue_id (N° tarea) o hu_id: con hu_id busca la
                              tarea hija de la HU y, si no existe, la crea antes de registrar.
    revisar-agile [ids]       Sprint y story points de tus tareas (o de los ids separados por coma)
    actualizar-agile <arch>   Asigna sprint y story points desde un JSON de .\pendientesgile-*.json
    cambiar-estado <arch>     Pasa tareas por una secuencia de estados desde un JSON de .\pendientes\estados-*.json
                              ([{ "issue_id": 78774, "estados": [42, 43], "avance": 100 }];
                              "estados" o "avance" pueden faltar)

  crear-tareas, registrar-tiempos, actualizar-agile y cambiar-estado SIMULAN por defecto: abren una página con lo que se
  enviaría y no cambian nada. Para enviar de verdad, agrega -Ejecutar.
  Las páginas quedan en .\vista\. Usa -SinVista para no abrir el navegador.

  Ejemplos:
    .\redmine.ps1 registrar-tiempos .\pendientes\tiempos-20261113.json
    .\redmine.ps1 registrar-tiempos .\pendientes\tiempos-20261113.json -Ejecutar
    .\redmine.ps1 tiempos-dia 2026-11-13

  API key: archivo .env de esta carpeta (REDMINE_API_KEY=...) o variable de entorno REDMINE_API_KEY. Ver cargar-api-key.ps1.
  Horas por día: -HorasDia 8 o variable de entorno REDMINE_HORAS_DIA (por defecto 8).
#>
param(
  [Parameter(Mandatory = $true, Position = 0)]
  [ValidateSet('yo', 'mis-tareas', 'tiempos-dia', 'leer-hu', 'sprints', 'crear-tareas', 'registrar-tiempos', 'revisar-agile', 'actualizar-agile', 'cambiar-estado')]
  [string]$Accion,
  [Parameter(Position = 1)] [string]$Objetivo,
  [switch]$Ejecutar,
  [switch]$SinVista,
  [double]$HorasDia = 0
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$utf8 = New-Object System.Text.UTF8Encoding($false)

# ---------- Configuración ----------
$Cfg = @{
  BaseUrl         = 'https://redmine.aleerp.com'
  UserId          = $null       # se detecta solo con la API key
  UserName        = ''
  TrackerTarea    = 21          # Tarea
  PrioridadNormal = 2           # Medio (Normal)
  ProyectoDefecto = 117         # ALE HIS
}
if ($HorasDia -le 0) { $HorasDia = $(if ($env:REDMINE_HORAS_DIA) { [double]$env:REDMINE_HORAS_DIA } else { 8 }) }

. (Join-Path $PSScriptRoot 'cargar-api-key.ps1')
$key = Get-RedmineApiKey
$Headers = @{ 'X-Redmine-API-Key' = $key }

foreach ($d in 'hu', 'pendientes', 'resultados', 'procesados', 'vista', 'descubrimiento') {
  New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot $d) | Out-Null
}
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'

# ---------- API ----------
function Invoke-Rm([string]$Metodo, [string]$Ruta, $Cuerpo = $null) {
  $p = @{ Uri = $Cfg.BaseUrl + $Ruta; Method = $Metodo; Headers = $Headers; UseBasicParsing = $true }
  if ($Cuerpo) {
    $p.Body = $utf8.GetBytes(($Cuerpo | ConvertTo-Json -Depth 10))
    $p.ContentType = 'application/json; charset=utf-8'
  }
  $r = Invoke-WebRequest @p
  $txt = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
  if ($txt.Trim()) { return $txt | ConvertFrom-Json } else { return $null }
}

function Get-ErrorText($err) {
  try {
    $s = $err.Exception.Response.GetResponseStream()
    $t = (New-Object IO.StreamReader($s, [Text.Encoding]::UTF8)).ReadToEnd()
    return "HTTP $([int]$err.Exception.Response.StatusCode): $t"
  } catch { return $err.Exception.Message }
}

function Get-MeId {
  if (-not $Cfg.UserId) {
    $u = (Invoke-Rm GET '/users/current.json').user
    $Cfg.UserId = $u.id
    $Cfg.UserName = "$($u.firstname) $($u.lastname)".Trim()
  }
  return $Cfg.UserId
}

$cacheIssues = @{}
function Get-Issue($id, [switch]$Hijas) {
  $k = "$id|$Hijas"
  if (-not $cacheIssues.ContainsKey($k)) {
    $ruta = "/issues/$id.json" + $(if ($Hijas) { '?include=children' } else { '' })
    $cacheIssues[$k] = (Invoke-Rm GET $ruta).issue
  }
  return $cacheIssues[$k]
}

$cacheAct = $null
function Get-Actividades {
  if (-not $script:cacheAct) {
    $script:cacheAct = @{}
    foreach ($a in (Invoke-Rm GET '/enumerations/time_entry_activities.json').time_entry_activities) {
      $script:cacheAct[[int]$a.id] = $a.name.Trim()
    }
  }
  return $script:cacheAct
}

$cacheSprints = @{}
function Get-SprintNombre($proyecto, $id) {
  if (-not $id) { return '' }
  if (-not $cacheSprints.ContainsKey("$proyecto")) {
    try { $cacheSprints["$proyecto"] = @((Invoke-Rm GET "/projects/$proyecto/agile_sprints.json").sprints) }
    catch { $cacheSprints["$proyecto"] = @() }
  }
  $s = $cacheSprints["$proyecto"] | Where-Object { $_.id -eq $id } | Select-Object -First 1
  if ($s) { return $s.name } else { return "Sprint id $id (no encontrado)" }
}

# Tarea con los datos del plugin Agile (sprint y story points)
function Get-IssueAgile($id) {
  $k = "agile|$id"
  if (-not $cacheIssues.ContainsKey($k)) { $cacheIssues[$k] = (Invoke-Rm GET "/issues/$id.json?include=agile_data").issue }
  return $cacheIssues[$k]
}

# Lee sprint y story points sin importar en qué propiedad los devuelva el plugin
function Get-AgileInfo($i) {
  $sid = $null; $sname = ''; $sp = $null
  foreach ($p in 'agile_data', 'agile') {
    $d = $i.$p
    if ($d) {
      if ($null -ne $d.story_points) { $sp = $d.story_points }
      if ($d.agile_sprint_id) { $sid = $d.agile_sprint_id }
      if ($d.agile_sprint) { $sid = $d.agile_sprint.id; $sname = $d.agile_sprint.name }
      if ($d.sprint) { $sid = $d.sprint.id; $sname = $d.sprint.name }
    }
  }
  foreach ($p in 'agile_sprint', 'sprint') { if ($i.$p) { $sid = $i.$p.id; $sname = $i.$p.name } }
  if ($null -eq $sp -and $null -ne $i.story_points) { $sp = $i.story_points }
  return [pscustomobject]@{ sprint_id = $sid; sprint = $sname; story_points = $sp }
}

# ---------- Archivos ----------
function Read-JsonFile([string]$ruta) {
  if (-not (Test-Path $ruta)) { throw "No existe el archivo: $ruta" }
  return @(Get-Content -Raw -Encoding UTF8 -Path $ruta | ConvertFrom-Json)
}
function Save-Json($obj, [string]$ruta) { [IO.File]::WriteAllText($ruta, ($obj | ConvertTo-Json -Depth 20), $utf8) }
function Move-Procesado([string]$ruta) {
  $dest = Join-Path (Join-Path $PSScriptRoot 'procesados') ("$stamp-" + (Split-Path $ruta -Leaf))
  Move-Item -Path $ruta -Destination $dest
}

# ---------- Tareas ----------
function New-TareaBody($t, $padre) {
  $issue = [ordered]@{
    project_id      = $(if ($t.proyecto_id) { $t.proyecto_id } else { $padre.project.id })
    tracker_id      = $Cfg.TrackerTarea
    parent_issue_id = $padre.id
    subject         = $t.subject
    priority_id     = $Cfg.PrioridadNormal
    assigned_to_id  = (Get-MeId)
  }
  foreach ($campo in 'description', 'start_date', 'due_date', 'estimated_hours', 'status_id') {
    if ($null -ne $t.$campo -and "$($t.$campo)" -ne '') { $issue[$campo] = $t.$campo }
  }
  if ($t.sprint_id -or $t.story_points) {
    $agile = [ordered]@{}
    if ($t.sprint_id) { $agile.agile_sprint_id = $t.sprint_id }
    if ($t.story_points) { $agile.story_points = $t.story_points }
    $issue.agile_data_attributes = $agile
  }
  return @{ issue = $issue }
}

# Busca la tarea de una HU entre sus hijas; si no existe, la crea (solo con -Ejecutar).
$cacheTareas = @{}
function Resolve-Tarea($e) {
  $clave = "$($e.hu_id)|$($e.tarea_subject)"
  if ($cacheTareas.ContainsKey($clave)) { return $cacheTareas[$clave] }
  $padre = Get-Issue $e.hu_id -Hijas
  $hijas = @($padre.children | Where-Object { $_.tracker.id -eq $Cfg.TrackerTarea })
  $sel = $null
  if ($e.tarea_subject) { $sel = $hijas | Where-Object { $_.subject.Trim() -eq "$($e.tarea_subject)".Trim() } | Select-Object -First 1 }
  elseif ($hijas.Count -eq 1) { $sel = $hijas[0] }
  elseif ($hijas.Count -gt 1) {
    throw "La HU $($e.hu_id) tiene varias tareas ($(($hijas | ForEach-Object { "#$($_.id) $($_.subject)" }) -join '; ')). Indica tarea_subject o issue_id."
  }
  if ($sel) {
    $r = [pscustomobject]@{ id = $sel.id; creada = $false; subject = $sel.subject; huSubject = $padre.subject; proyecto = $padre.project.id }
  } else {
    $subject = $(if ($e.tarea_subject) { $e.tarea_subject } else { 'FRONTEND' })
    $t = [pscustomobject]@{ subject = $subject; start_date = $e.spent_on; sprint_id = $e.sprint_id; estimated_hours = $e.tarea_estimated_hours }
    $cuerpo = New-TareaBody $t $padre
    $nuevoId = $null
    if ($Ejecutar) {
      $nuevoId = (Invoke-Rm POST '/issues.json' $cuerpo).issue.id
      Write-Host "CREADA   tarea #$nuevoId '$subject' bajo la HU $($e.hu_id)" -ForegroundColor Green
    }
    $r = [pscustomobject]@{ id = $nuevoId; creada = $true; subject = $subject; huSubject = $padre.subject; proyecto = $padre.project.id; sprint = $e.sprint_id }
  }
  $cacheTareas[$clave] = $r
  return $r
}

# ---------- Vista HTML ----------
function Enc($s) { return [System.Net.WebUtility]::HtmlEncode("$s") }
function Link($id) { if ($id) { return "<a href='$($Cfg.BaseUrl)/issues/$id' target='_blank' rel='noopener'>#$id</a>" } else { return '' } }
function Badge($tipo, $texto) { return "<span class='badge $tipo'>$(Enc $texto)</span>" }
function Fmt($n) { return ([double]$n).ToString('0.##', [Globalization.CultureInfo]::GetCultureInfo('es-CO')) }

$Css = @'
:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2430;--muted:#5d6878;--line:#e3e7ed;--brand:#0b2545;
--blue:#1d5fd1;--blue-bg:#e6efff;--amber:#9a5b00;--amber-bg:#fff2d6;--green:#1d7a3a;--green-bg:#e3f5e8;
--red:#b42318;--red-bg:#fde8e7;--gray:#5d6878;--gray-bg:#eef1f5;--code:#f0f2f6}
@media (prefers-color-scheme:dark){:root{--bg:#12161c;--card:#1a2029;--ink:#e6e9ee;--muted:#9aa5b4;--line:#2b3340;--brand:#9cc3ff;
--blue:#8fb6ff;--blue-bg:#1d2b45;--amber:#f2c56b;--amber-bg:#3a2e14;--green:#7fd39a;--green-bg:#17301f;--red:#ff9b92;--red-bg:#3d1c1a;--gray:#a7b1bf;--gray-bg:#252c37;--code:#222935}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:22px;margin:0 0 4px;color:var(--brand)}h2{font-size:16px;margin:28px 0 10px}
.meta{color:var(--muted);font-size:13px;margin-bottom:16px}
.banner{border-radius:10px;padding:12px 16px;margin:12px 0;border:1px solid var(--line)}
.banner.sim{background:var(--amber-bg);color:var(--amber)}.banner.ok{background:var(--green-bg);color:var(--green)}.banner.err{background:var(--red-bg);color:var(--red)}
.cmd{display:flex;gap:8px;align-items:stretch;margin:8px 0 4px}
.cmd code{flex:1;background:var(--code);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font:13px Consolas,monospace;overflow-x:auto;white-space:nowrap}
button{border:0;border-radius:8px;background:var(--brand);color:var(--card);padding:0 14px;font-weight:600;cursor:pointer}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.card .lbl{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em}
.card .big{font-size:26px;font-weight:700;margin:2px 0}
.bar{height:8px;background:var(--gray-bg);border-radius:4px;overflow:hidden;margin-top:8px;display:flex}
.bar i{display:block;height:100%}.bar .a{background:var(--gray)}.bar .b{background:var(--blue)}.bar .c{background:var(--red)}
.warn{color:var(--red);font-weight:600}
.tbl{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:760px}
th,td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;background:var(--gray-bg)}
tr:last-child td{border-bottom:0}td.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.sub{color:var(--muted);font-size:12px}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
.badge.nuevo{background:var(--blue-bg);color:var(--blue)}.badge.crear{background:var(--amber-bg);color:var(--amber)}
.badge.ok{background:var(--green-bg);color:var(--green)}.badge.dup{background:var(--gray-bg);color:var(--gray)}.badge.err{background:var(--red-bg);color:var(--red)}.badge.env{background:var(--amber-bg);color:var(--amber)}
details{margin-top:6px}summary{cursor:pointer;color:var(--muted);font-size:12px}
pre{background:var(--code);border-radius:8px;padding:10px;font:12px Consolas,monospace;overflow-x:auto;margin:6px 0 0}
.legend{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0;color:var(--muted);font-size:12px;align-items:center}
footer{color:var(--muted);font-size:12px;margin-top:28px}
'@

$Js = @'
document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){
var t=b.getAttribute('data-copy');function ok(){b.textContent='Copiado';setTimeout(function(){b.textContent='Copiar'},1500)}
if(navigator.clipboard){navigator.clipboard.writeText(t).then(ok,fb)}else{fb()}
function fb(){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy');ok()}catch(e){}document.body.removeChild(a)}})});
'@

function Save-Vista([string]$nombre, [string]$titulo, [string]$cuerpo) {
  $ruta = Join-Path (Join-Path $PSScriptRoot 'vista') "$nombre-$stamp.html"
  $html = "<!doctype html><html lang='es'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>" +
          "<title>$(Enc $titulo)</title><style>$Css</style></head><body><main>$cuerpo" +
          "<footer>Generado por redmine.ps1 · $(Get-Date -Format 'yyyy-MM-dd HH:mm') · $(Enc $Cfg.UserName)</footer></main><script>$Js</script></body></html>"
  [IO.File]::WriteAllText($ruta, $html, $utf8)
  Write-Host "Vista: $ruta" -ForegroundColor Cyan
  if (-not $SinVista) { Start-Process $ruta }
}

function Html-Encabezado([string]$titulo, [string]$archivo) {
  $h = "<h1>$(Enc $titulo)</h1><div class='meta'>Usuario: <b>$(Enc $Cfg.UserName)</b> (id $($Cfg.UserId))"
  if ($archivo) { $h += " · Archivo: $(Enc (Split-Path $archivo -Leaf))" }
  return $h + " · Redmine: $(Enc $Cfg.BaseUrl)</div>"
}

function Html-Banner([string]$accion, [string]$archivo, [int]$errores) {
  if (-not $Ejecutar) {
    $cmd = "powershell -ExecutionPolicy Bypass -File .\redmine.ps1 $accion `"$archivo`" -Ejecutar"
    return "<div class='banner sim'><b>Simulación.</b> Todavía no se ha enviado nada a Redmine. Revisa la tabla y, si todo está bien, ejecuta este comando en la carpeta de la herramienta:</div>" +
           "<div class='cmd'><code>$(Enc $cmd)</code><button data-copy='$(Enc $cmd)'>Copiar</button></div>"
  }
  if ($errores -gt 0) { return "<div class='banner err'><b>Enviado con $errores error(es).</b> Revisa las filas en rojo; el archivo se queda en pendientes para corregirlo.</div>" }
  return "<div class='banner ok'><b>Enviado a Redmine.</b> Los enlaces abren cada tarea en Redmine.</div>"
}

# ---------- Acciones ----------
switch ($Accion) {

  'yo' {
    $id = Get-MeId
    Write-Host "Usuario: $($Cfg.UserName) (id $id)"
  }

  'mis-tareas' {
    Get-MeId | Out-Null
    $r = Invoke-Rm GET "/issues.json?assigned_to_id=me&status_id=open&sort=updated_on:desc&limit=100"
    $lista = @($r.issues | ForEach-Object { [pscustomobject]@{
      id = $_.id; tipo = $_.tracker.name; padre = $_.parent.id; proyecto = $_.project.name
      estado = $_.status.name; inicio = $_.start_date; fin = $_.due_date; nombre = $_.subject } })
    Save-Json $lista (Join-Path $PSScriptRoot 'hu\mis-tareas.json')
    $lista | Format-Table id, tipo, padre, estado, nombre -AutoSize
    $filas = ($lista | ForEach-Object {
      "<tr><td>$(Link $_.id)</td><td>$(Enc $_.tipo)</td><td>$(Link $_.padre)</td><td>$(Enc $_.nombre)<div class='sub'>$(Enc $_.proyecto)</div></td><td>$(Enc $_.estado)</td><td>$(Enc $_.inicio)</td><td>$(Enc $_.fin)</td></tr>" }) -join ''
    $body = (Html-Encabezado 'Mis tareas abiertas' $null) +
      "<div class='tbl'><table><thead><tr><th>N°</th><th>Tipo</th><th>Padre (HU)</th><th>Nombre</th><th>Estado</th><th>Inicio</th><th>Fin</th></tr></thead><tbody>$filas</tbody></table></div>"
    Save-Vista 'mis-tareas' 'Mis tareas abiertas' $body
  }

  'tiempos-dia' {
    $fecha = $(if ($Objetivo) { $Objetivo } else { Get-Date -Format 'yyyy-MM-dd' })
    $me = Get-MeId
    $r = Invoke-Rm GET "/time_entries.json?user_id=$me&from=$fecha&to=$fecha&limit=100"
    $lista = @($r.time_entries | ForEach-Object { [pscustomobject]@{
      id = $_.id; tarea = $_.issue.id; horas = [double]$_.hours; actividad = $_.activity.name; comentario = $_.comments } })
    Save-Json $lista (Join-Path $PSScriptRoot "hu\tiempos-$fecha.json")
    $lista | Format-Table -AutoSize
    $total = ($lista | Measure-Object -Property horas -Sum).Sum
    if (-not $total) { $total = 0 }
    Write-Host "Total registrado el $($fecha): $total h"
    $filas = ($lista | ForEach-Object {
      $iss = $null; try { $iss = Get-Issue $_.tarea } catch {}
      "<tr><td>$(Link $_.tarea)<div class='sub'>$(Enc $iss.subject)</div></td><td>$(Link $iss.parent.id)</td><td class='num'>$(Fmt $_.horas)</td><td>$(Enc $_.actividad)</td><td>$(Enc $_.comentario)</td></tr>" }) -join ''
    $pct = [math]::Min(100, [math]::Round(100 * $total / $HorasDia))
    $body = (Html-Encabezado "Tiempos registrados el $fecha" $null) +
      "<div class='cards'><div class='card'><div class='lbl'>Total del día</div><div class='big'>$(Fmt $total) h</div><div class='sub'>de $(Fmt $HorasDia) h por día</div><div class='bar'><i class='a' style='width:$pct%'></i></div></div></div>" +
      "<h2>Detalle</h2><div class='tbl'><table><thead><tr><th>Tarea</th><th>HU</th><th>Horas</th><th>Actividad</th><th>Comentario</th></tr></thead><tbody>$filas</tbody></table></div>"
    Save-Vista "tiempos-$fecha" "Tiempos $fecha" $body
  }

  'leer-hu' {
    if (-not $Objetivo) { throw 'Indica el número de la HU. Ej.: .\redmine.ps1 leer-hu 78432' }
    $hu = (Invoke-Rm GET "/issues/$Objetivo.json?include=children,relations,attachments").issue
    Save-Json $hu (Join-Path $PSScriptRoot "hu\$Objetivo.json")
    $cf = ($hu.custom_fields | Where-Object { $_.value } | ForEach-Object { "- **$($_.name.Trim())**: $(@($_.value) -join ', ')" }) -join "`n"
    $hijos = ($hu.children | ForEach-Object { "- #$($_.id) [$($_.tracker.name)] $($_.subject)" }) -join "`n"
    # Bloqueos registrados en Redmine (relaciones "bloquea" / "precede")
    $nombresRel = @{ blocks = 'bloquea a'; blocked = 'bloqueada por'; precedes = 'precede a'; follows = 'sigue a'; relates = 'relacionada con'; duplicates = 'duplica a'; duplicated = 'duplicada por'; copied_to = 'copiada a'; copied_from = 'copiada de' }
    $relaciones = @($hu.relations | Where-Object { $_ } | ForEach-Object {
      $otro = $(if ($_.issue_id -eq $hu.id) { $_.issue_to_id } else { $_.issue_id })
      $tipo = $_.relation_type
      if ($_.issue_to_id -eq $hu.id) { $tipo = @{ blocks = 'blocked'; precedes = 'follows'; duplicates = 'duplicated'; copied_to = 'copied_from' }[$tipo]; if (-not $tipo) { $tipo = $_.relation_type } }
      $asunto = ''; $estado = ''
      try { $o = Get-Issue $otro; $asunto = $o.subject; $estado = $o.status.name } catch {}
      [pscustomobject]@{ tipo = $tipo; id = $otro; asunto = $asunto; estado = $estado }
    })
    $bloqueos = @($relaciones | Where-Object { $_.tipo -in 'blocked', 'follows' })
    $txtBloqueos = $(if ($bloqueos.Count) { ($bloqueos | ForEach-Object { "- **$($nombresRel[$_.tipo])** #$($_.id) $($_.asunto) ($($_.estado))" }) -join "`n" } else { '_Ninguno registrado en Redmine._' })
    $otrasRel = @($relaciones | Where-Object { $_.tipo -notin 'blocked', 'follows' })
    $txtOtras = $(if ($otrasRel.Count) { "`n`nOtras relaciones:`n" + (($otrasRel | ForEach-Object { "- $($nombresRel[$_.tipo]) #$($_.id) $($_.asunto) ($($_.estado))" }) -join "`n") } else { '' })

    # Posibles listas (desplegables) mencionadas en la descripción: pueden bloquear si sus elementos no existen en la base
    $patronListas = '(?i)\b(listas?|desplegables?|dropdowns?|select(or|ores)?|combos?|cat[aá]logos?|opciones|elementos de lista|lista de valores)\b'
    $lineasListas = @("$($hu.description)" -split "`r?`n" | ForEach-Object { ($_.Trim() -replace '^[-*•]+\s*', '') } | Where-Object { $_ -and $_ -match $patronListas } | Select-Object -Unique)
    $txtListas = $(if ($lineasListas.Count) { ($lineasListas | ForEach-Object { "- $_" }) -join "`n" } else { '_No se detectaron menciones a listas en la descripción. Revisa igual el diseño en Figma._' })
    $sqlPath = Join-Path $PSScriptRoot "hu\$Objetivo-listas.sql"
    $comentarios = ($lineasListas | ForEach-Object { "--   $_" }) -join "`r`n"
    $sql = @"
-- HU $($hu.id) - $($hu.subject)
-- Verificación de listas (prv_listas_elementos) que usa la HU. Solo consultas SELECT: no modifican nada.
-- Córrelas en tu cliente de base de datos (DBeaver, pgAdmin) contra la base del ambiente que corresponda.
-- El agente @hu llena los <...> con las listas y valores de la HU. Si lo haces a mano, reemplázalos tú.
--
-- Líneas de la HU que mencionan listas:
$comentarios
-- -----------------------------------------------------------------------------------------------

-- 1) ¿En qué esquema están las tablas de listas?
SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_name IN ('prv_listas_tipos', 'prv_listas_elementos')
ORDER BY 1, 2;

-- 2) Buscar el tipo de lista por nombre (prv_lista_tipo_id; es el typeForId de app-dropdown-list-elements)
SELECT lt.*
FROM public.prv_listas_tipos lt
WHERE lt.nombre ILIKE '%<nombre de la lista>%';

-- 3) ¿Existen los valores que pide la HU? (estado: OK / INACTIVO / NO EXISTE)
WITH esperados(nombre) AS (
  VALUES ('<valor 1>'), ('<valor 2>')
)
SELECT e.nombre AS valor_esperado, le.id, le.codigo, le.nombre, le.activo,
       CASE WHEN le.id IS NULL THEN 'NO EXISTE'
            WHEN le.activo <> 1 THEN 'INACTIVO'
            ELSE 'OK' END AS estado
FROM esperados e
LEFT JOIN public.prv_listas_elementos le
       ON le.deleted_at IS NULL
      AND le.prv_lista_tipo_id = <id del tipo de lista>
      AND UPPER(TRIM(le.nombre)) = UPPER(TRIM(e.nombre))
ORDER BY e.nombre;

-- 4) Lista hija de un elemento (prv_lista_elemento_id; es el listElementId de app-dropdown-list-elements)
SELECT le.id, le.codigo, le.nombre, le.activo
FROM public.prv_listas_elementos le
WHERE le.deleted_at IS NULL
  AND le.prv_lista_elemento_id = <id del elemento padre>
ORDER BY le.nombre;
"@
    [IO.File]::WriteAllText($sqlPath, ($sql -replace "`r?`n", "`r`n"), $utf8)
    $md = @"
# $($hu.id) - $($hu.subject)

- **Proyecto**: $($hu.project.name) ($($hu.project.id))
- **Tracker**: $($hu.tracker.name) · **Estado**: $($hu.status.name)
- **Asignada a**: $($hu.assigned_to.name)
- **Padre (épica)**: $($hu.parent.id)
- **Inicio**: $($hu.start_date) · **Fin**: $($hu.due_date)
$cf

## Tareas hijas
$hijos

## Bloqueos
$txtBloqueos$txtOtras

## Listas y elementos (posibles bloqueos)
Líneas de la descripción que mencionan listas o desplegables. Si los elementos no existen en la base, la HU queda bloqueada.
Consultas para verificarlo: ``hu\$Objetivo-listas.sql``.

$txtListas

## Descripción
$($hu.description)
"@
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot "hu\$Objetivo.md"), $md, $utf8)
    Write-Host "HU $Objetivo guardada en .\hu\$Objetivo.md, .\hu\$Objetivo.json y .\hu\$Objetivo-listas.sql"
    if ($bloqueos.Count) { Write-Host "Bloqueada por: $(($bloqueos | ForEach-Object { "#$($_.id)" }) -join ', ')" -ForegroundColor Yellow }
    if ($lineasListas.Count) { Write-Host "Menciona listas en $($lineasListas.Count) línea(s): verifica con hu\$Objetivo-listas.sql" -ForegroundColor Yellow }
  }

  'sprints' {
    $proy = $(if ($Objetivo) { $Objetivo } else { $Cfg.ProyectoDefecto })
    $s = Invoke-Rm GET "/projects/$proy/agile_sprints.json"
    $lista = $s.sprints | Sort-Object start_date | Select-Object id, name, start_date, end_date
    Save-Json $lista (Join-Path $PSScriptRoot "hu\sprints-$proy.json")
    $lista | Select-Object -Last 8 | Format-Table -AutoSize
  }

  'crear-tareas' {
    if (-not $Objetivo) { throw 'Indica el archivo JSON de tareas.' }
    Get-MeId | Out-Null
    $tareas = Read-JsonFile $Objetivo
    $filas = @(); $resultados = @()
    foreach ($t in $tareas) {
      $f = [ordered]@{ clave = $t.clave; hu = $t.parent_issue_id; huNombre = ''; nombre = $t.subject; inicio = $t.start_date; fin = $t.due_date
                       horas = $t.estimated_hours; sprint = ''; estado = ''; detalle = ''; id = $null; payload = '' }
      try {
        $padre = Get-Issue $t.parent_issue_id -Hijas
        $f.huNombre = $padre.subject
        $f.sprint = Get-SprintNombre $(if ($t.proyecto_id) { $t.proyecto_id } else { $padre.project.id }) $t.sprint_id
        $existe = $padre.children | Where-Object { $_ -and $_.subject.Trim() -eq "$($t.subject)".Trim() } | Select-Object -First 1
        if ($existe) {
          $f.estado = 'dup'; $f.id = $existe.id; $f.detalle = 'La HU ya tiene una tarea con ese nombre'
        } else {
          $cuerpo = New-TareaBody $t $padre
          $f.payload = $cuerpo | ConvertTo-Json -Depth 10
          if ($Ejecutar) {
            $f.id = (Invoke-Rm POST '/issues.json' $cuerpo).issue.id
            $f.estado = 'ok'
            Write-Host "CREADA   $($t.clave) -> #$($f.id) '$($t.subject)'" -ForegroundColor Green
          } else { $f.estado = 'nuevo' }
        }
      } catch {
        $f.estado = 'err'; $f.detalle = Get-ErrorText $_
        Write-Host "ERROR    $($t.clave): $($f.detalle)" -ForegroundColor Red
      }
      $filas += [pscustomobject]$f
      $resultados += [pscustomobject]@{ clave = $f.clave; id = $f.id; subject = $f.nombre
        estado = $(switch ($f.estado) { 'ok' { 'creada' } 'dup' { 'ya existía' } 'nuevo' { 'simulada' } default { "error: $($f.detalle)" } }) }
    }
    $nErr = @($filas | Where-Object { $_.estado -eq 'err' }).Count
    if ($Ejecutar) {
      Save-Json $resultados (Join-Path $PSScriptRoot "resultados\tareas-$stamp.json")
      if ($nErr -eq 0) { Move-Procesado $Objetivo }
    }
    $etq = @{ nuevo = 'Se creará'; ok = 'Creada'; dup = 'Ya existe'; err = 'Error' }
    $html = ($filas | ForEach-Object {
      $det = $(if ($_.payload) { "<details><summary>Ver datos que se envían</summary><pre>$(Enc $_.payload)</pre></details>" } else { '' })
      "<tr><td>$(Badge $_.estado $etq[$_.estado])$(if ($_.detalle) { "<div class='sub'>$(Enc $_.detalle)</div>" })</td><td>$(Enc $_.clave)</td><td>$(Link $_.hu)<div class='sub'>$(Enc $_.huNombre)</div></td>" +
      "<td><b>$(Enc $_.nombre)</b>$(if ($_.id) { "<div class='sub'>$(Link $_.id)</div>" })$det</td><td>$(Enc $_.inicio)</td><td>$(Enc $_.fin)</td><td class='num'>$(if ($_.horas) { Fmt $_.horas })</td><td>$(Enc $_.sprint)</td></tr>" }) -join ''
    $n = @{}; foreach ($k in 'nuevo', 'ok', 'dup', 'err') { $n[$k] = @($filas | Where-Object { $_.estado -eq $k }).Count }
    $titulo = $(if ($Ejecutar) { 'Resultado: creación de tareas' } else { 'Simulación: creación de tareas' })
    $body = (Html-Encabezado $titulo $Objetivo) + (Html-Banner 'crear-tareas' $Objetivo $nErr) +
      "<div class='cards'><div class='card'><div class='lbl'>$(if ($Ejecutar) { 'Creadas' } else { 'Se crearán' })</div><div class='big'>$($n.nuevo + $n.ok)</div></div>" +
      "<div class='card'><div class='lbl'>Ya existen</div><div class='big'>$($n.dup)</div></div><div class='card'><div class='lbl'>Errores</div><div class='big'>$($n.err)</div></div></div>" +
      "<h2>Tareas</h2><div class='tbl'><table><thead><tr><th>Estado</th><th>Clave</th><th>HU</th><th>Tarea</th><th>Inicio</th><th>Fin</th><th>Horas est.</th><th>Sprint</th></tr></thead><tbody>$html</tbody></table></div>" +
      "<p class='sub'>Revisa en Redmine que cada tarea nueva quedó en el sprint: el campo de sprint del plugin Agile por API aún no está confirmado.</p>"
    Save-Vista 'crear-tareas' $titulo $body
  }

  'registrar-tiempos' {
    if (-not $Objetivo) { throw 'Indica el archivo JSON de tiempos.' }
    $me = Get-MeId
    $acts = Get-Actividades
    $tiempos = Read-JsonFile $Objetivo

    # Lo que ya está registrado en cada fecha (para duplicados y totales)
    $previos = @{}
    foreach ($fch in ($tiempos | ForEach-Object { "$($_.spent_on)" } | Sort-Object -Unique)) {
      $previos[$fch] = @((Invoke-Rm GET "/time_entries.json?user_id=$me&from=$fch&to=$fch&limit=100").time_entries)
    }

    $filas = @(); $resultados = @()
    foreach ($e in $tiempos) {
      $f = [ordered]@{ fecha = "$($e.spent_on)"; tarea = $e.issue_id; tareaNombre = ''; hu = $e.hu_id; huNombre = ''
                       horas = [double]$e.hours; actividad = ''; comentario = $e.comments; estado = ''; detalle = ''; id = $null; tareaCreada = $false }
      try {
        if (-not $acts.ContainsKey([int]$e.activity_id)) { throw "La actividad $($e.activity_id) no existe en Redmine." }
        $f.actividad = $acts[[int]$e.activity_id]
        if (-not $e.spent_on -or -not $e.hours) { throw 'Falta la fecha o las horas.' }

        if ($e.issue_id) {
          $iss = Get-Issue $e.issue_id
          $f.tareaNombre = $iss.subject
          if ($iss.parent) { $f.hu = $iss.parent.id; try { $f.huNombre = (Get-Issue $iss.parent.id).subject } catch {} }
        } elseif ($e.hu_id) {
          $res = Resolve-Tarea $e
          $f.tarea = $res.id; $f.tareaNombre = $res.subject; $f.huNombre = $res.huSubject; $f.tareaCreada = $res.creada
          if ($res.creada) {
            $sp = Get-SprintNombre $res.proyecto $e.sprint_id
            $f.detalle = $(if ($Ejecutar) { "Tarea nueva creada" } else { "Se creará la tarea '$($res.subject)'" }) + $(if ($sp) { " · $sp" } else { ' · sin sprint' })
          }
        } else { throw 'La fila no tiene issue_id ni hu_id.' }

        $dup = $null
        if ($f.tarea) {
          $dup = $previos[$f.fecha] | Where-Object { $_.issue.id -eq $f.tarea -and [double]$_.hours -eq $f.horas -and "$($_.comments)".Trim() -eq "$($f.comentario)".Trim() } | Select-Object -First 1
        }
        if ($dup) {
          $f.estado = 'dup'; $f.id = $dup.id; $f.detalle = "Ya está registrado (id $($dup.id))"
        } elseif (-not $Ejecutar) {
          $f.estado = $(if ($f.tareaCreada) { 'crear' } else { 'nuevo' })
        } else {
          $cuerpo = @{ time_entry = [ordered]@{ issue_id = $f.tarea; spent_on = $f.fecha; hours = $f.horas; activity_id = [int]$e.activity_id; comments = $f.comentario } }
          $f.id = (Invoke-Rm POST '/time_entries.json' $cuerpo).time_entry.id
          $f.estado = 'ok'
          Write-Host "REGISTRADO #$($f.tarea) $($f.fecha) $($f.horas)h (id $($f.id))" -ForegroundColor Green
        }
      } catch {
        $f.estado = 'err'; $f.detalle = $(if ($_.Exception.Response) { Get-ErrorText $_ } else { $_.Exception.Message })
        Write-Host "ERROR    $($f.fecha) $($f.horas)h: $($f.detalle)" -ForegroundColor Red
      }
      $filas += [pscustomobject]$f
      $resultados += [pscustomobject]@{ hu_id = $f.hu; tarea_creada = $f.tareaCreada; issue_id = $f.tarea; spent_on = $f.fecha; hours = $f.horas; id = $f.id
        estado = $(switch ($f.estado) { 'ok' { 'registrado' } 'dup' { 'ya existía' } 'nuevo' { 'simulado' } 'crear' { 'simulado (tarea por crear)' } default { "error: $($f.detalle)" } }) }
    }

    $nErr = @($filas | Where-Object { $_.estado -eq 'err' }).Count
    if ($Ejecutar) {
      Save-Json $resultados (Join-Path $PSScriptRoot "resultados\tiempos-$stamp.json")
      if ($nErr -eq 0) { Move-Procesado $Objetivo }
    }

    # Tarjetas por día
    $cards = ''
    foreach ($fch in ($previos.Keys | Sort-Object)) {
      $ya = ($previos[$fch] | Measure-Object -Property hours -Sum).Sum; if (-not $ya) { $ya = 0 }
      $nuevo = ($filas | Where-Object { $_.fecha -eq $fch -and $_.estado -in 'nuevo', 'crear', 'ok' } | Measure-Object -Property horas -Sum).Sum; if (-not $nuevo) { $nuevo = 0 }
      $tot = $ya + $nuevo
      $base = [math]::Max($tot, $HorasDia)
      $wa = [math]::Round(100 * $ya / $base); $wb = [math]::Round(100 * $nuevo / $base)
      $aviso = $(if ($tot -gt $HorasDia) { "<div class='warn'>Pasa de $(Fmt $HorasDia) h por día</div>" } elseif ($tot -lt $HorasDia) { "<div class='sub'>Faltan $(Fmt ($HorasDia - $tot)) h para $(Fmt $HorasDia) h</div>" } else { "<div class='sub'>Día completo</div>" })
      $cards += "<div class='card'><div class='lbl'>$fch</div><div class='big'>$(Fmt $tot) h</div>" +
                "<div class='sub'>Ya registrado: $(Fmt $ya) h · $(if ($Ejecutar) { 'Enviado' } else { 'Nuevo' }): $(Fmt $nuevo) h</div>" +
                "<div class='bar'><i class='a' style='width:$wa%'></i><i class='b' style='width:$wb%'></i></div>$aviso</div>"
    }

    $etq = @{ nuevo = 'Se registrará'; crear = 'Crea tarea y registra'; ok = 'Registrado'; dup = 'Ya existe'; err = 'Error' }
    $tbody = ($filas | Sort-Object fecha | ForEach-Object {
      $tareaHtml = $(if ($_.tarea) { "$(Link $_.tarea) " } else { "<i>nueva</i> " }) + (Enc $_.tareaNombre)
      "<tr><td>$(Badge $_.estado $etq[$_.estado])$(if ($_.detalle) { "<div class='sub'>$(Enc $_.detalle)</div>" })</td><td>$(Enc $_.fecha)</td>" +
      "<td>$tareaHtml</td><td>$(Link $_.hu)<div class='sub'>$(Enc $_.huNombre)</div></td><td class='num'><b>$(Fmt $_.horas)</b></td><td>$(Enc $_.actividad)</td><td>$(Enc $_.comentario)</td></tr>" }) -join ''

    $prevHtml = ''
    foreach ($fch in ($previos.Keys | Sort-Object)) {
      foreach ($p in $previos[$fch]) {
        $prevHtml += "<tr><td>$(Enc $fch)</td><td>$(Link $p.issue.id)</td><td class='num'>$(Fmt $p.hours)</td><td>$(Enc $p.activity.name)</td><td>$(Enc $p.comments)</td></tr>"
      }
    }
    if (-not $prevHtml) { $prevHtml = "<tr><td colspan='5' class='sub'>No había tiempos registrados en estas fechas.</td></tr>" }

    $titulo = $(if ($Ejecutar) { 'Resultado: registro de tiempos' } else { 'Simulación: registro de tiempos' })
    $body = (Html-Encabezado $titulo $Objetivo) + (Html-Banner 'registrar-tiempos' $Objetivo $nErr) +
      "<div class='cards'>$cards</div>" +
      "<div class='legend'><span><span class='badge dup'>&nbsp;</span> ya registrado antes</span><span><span class='badge nuevo'>&nbsp;</span> $(if ($Ejecutar) { 'enviado ahora' } else { 'por enviar' })</span></div>" +
      "<h2>Tiempos de este archivo</h2><div class='tbl'><table><thead><tr><th>Estado</th><th>Fecha</th><th>Tarea</th><th>HU</th><th>Horas</th><th>Actividad</th><th>Comentario</th></tr></thead><tbody>$tbody</tbody></table></div>" +
      "<h2>Ya registrado en Redmine $(if ($Ejecutar) { 'antes de este envío' } else { 'en esas fechas' })</h2><div class='tbl'><table><thead><tr><th>Fecha</th><th>Tarea</th><th>Horas</th><th>Actividad</th><th>Comentario</th></tr></thead><tbody>$prevHtml</tbody></table></div>"
    Save-Vista 'registrar-tiempos' $titulo $body
  }

  'revisar-agile' {
    Get-MeId | Out-Null
    if ($Objetivo) {
      $ids = @($Objetivo -split '[,; ]+' | Where-Object { $_ } | ForEach-Object { [int]$_ })
    } else {
      $r = Invoke-Rm GET "/issues.json?assigned_to_id=me&status_id=*&tracker_id=$($Cfg.TrackerTarea)&updated_on=%3E%3D$(Get-Date (Get-Date).AddDays(-30) -Format 'yyyy-MM-dd')&sort=updated_on:desc&limit=100"
      $ids = @($r.issues | ForEach-Object { $_.id })
    }
    $lista = @(); $crudo = $null
    foreach ($id in $ids) {
      $i = Get-IssueAgile $id
      if (-not $crudo) { $crudo = $i; Save-Json $i (Join-Path $PSScriptRoot 'descubrimiento\agile_issue.json') }
      $a = Get-AgileInfo $i
      $lista += [pscustomobject]@{ id = $i.id; padre = $i.parent.id; estado = $i.status.name; nombre = $i.subject
        sprint_id = $a.sprint_id; sprint = $(if ($a.sprint) { $a.sprint } else { Get-SprintNombre $i.project.id $a.sprint_id })
        story_points = $a.story_points; horas = $i.spent_hours }
    }
    Save-Json $lista (Join-Path $PSScriptRoot "resultados\agile-revision-$stamp.json")
    $lista | Format-Table id, padre, estado, sprint, story_points, horas, nombre -AutoSize
    $filas = ($lista | ForEach-Object {
      "<tr><td>$(Link $_.id)</td><td>$(Link $_.padre)</td><td>$(Enc $_.nombre)</td><td>$(Enc $_.estado)</td><td>$(if ($_.sprint) { Enc $_.sprint } else { Badge 'err' 'Sin sprint' })</td>" +
      "<td class='num'>$(if ($null -ne $_.story_points -and "$($_.story_points)" -ne '') { Enc $_.story_points } else { Badge 'err' 'Sin SP' })</td><td class='num'>$(if ($_.horas) { Fmt $_.horas })</td></tr>" }) -join ''
    $body = (Html-Encabezado 'Sprint y story points de mis tareas' $null) +
      "<div class='tbl'><table><thead><tr><th>N°</th><th>HU</th><th>Tarea</th><th>Estado</th><th>Sprint</th><th>Story points</th><th>Horas</th></tr></thead><tbody>$filas</tbody></table></div>" +
      "<p class='sub'>La respuesta completa de la primera tarea quedó en descubrimiento\agile_issue.json para confirmar dónde trae Redmine el sprint y los story points.</p>"
    Save-Vista 'revisar-agile' 'Sprint y story points' $body
  }

  'actualizar-agile' {
    if (-not $Objetivo) { throw 'Indica el archivo JSON (pendientes\agile-*.json).' }
    Get-MeId | Out-Null
    $filas = @(); $resultados = @()
    foreach ($t in (Read-JsonFile $Objetivo)) {
      $f = [ordered]@{ id = [int]$t.issue_id; nombre = ''; antes = ''; despues = ''; estado = ''; detalle = '' }
      try {
        $i = Get-IssueAgile $f.id
        $f.nombre = $i.subject
        $a = Get-AgileInfo $i
        $nombreSprint = Get-SprintNombre $i.project.id $t.sprint_id
        $visible = @('agile_data', 'agile', 'agile_sprint', 'sprint', 'story_points' | Where-Object { $i.PSObject.Properties[$_] }).Count -gt 0
        $f.antes = if (-not $visible) { 'Redmine no lo muestra por API' } else { "$(if ($a.sprint_id) { Get-SprintNombre $i.project.id $a.sprint_id } else { 'sin sprint' }) · $(if ("$($a.story_points)" -ne '') { "$($a.story_points) SP" } else { 'sin SP' })" }
        $f.despues = "$(if ($t.sprint_id) { $nombreSprint } else { '(sin cambio)' }) · $(if ($null -ne $t.story_points) { "$($t.story_points) SP" } else { '(sin cambio)' })"
        $agile = [ordered]@{}
        if ($t.sprint_id) { $agile.agile_sprint_id = $t.sprint_id }
        if ($null -ne $t.story_points) { $agile.story_points = $t.story_points }
        if ($Ejecutar) {
          Invoke-Rm PUT "/issues/$($f.id).json" @{ issue = @{ agile_data_attributes = $agile } } | Out-Null
          $cacheIssues.Remove("agile|$($f.id)")
          $leida = Get-IssueAgile $f.id
          $b = Get-AgileInfo $leida
          $expone = @('agile_data', 'agile', 'agile_sprint', 'sprint', 'story_points' | Where-Object { $leida.PSObject.Properties[$_] }).Count -gt 0
          if (-not $expone) {
            $f.estado = 'env'; $f.detalle = 'Redmine aceptó el cambio, pero su API no devuelve el sprint ni los story points: confírmalo en el tablero Agile.'
            Write-Host "ENVIADA #$($f.id) -> $($f.despues) (confirmar en el tablero)" -ForegroundColor Green
            $filas += [pscustomobject]$f
            $resultados += [pscustomobject]@{ issue_id = $f.id; antes = $f.antes; despues = $f.despues; estado = 'enviada (confirmar en el tablero)' }
            continue
          }
          $okSprint = (-not $t.sprint_id) -or ("$($b.sprint_id)" -eq "$($t.sprint_id)")
          $okSp = ($null -eq $t.story_points) -or ("$($b.story_points)" -eq "$($t.story_points)")
          if ($okSprint -and $okSp) {
            $f.estado = 'ok'
            Write-Host "ACTUALIZADA #$($f.id) -> $($f.despues)" -ForegroundColor Green
          } else {
            $f.estado = 'err'; $f.detalle = "Redmine respondió sin error pero al leerla quedó: sprint $($b.sprint_id), SP $($b.story_points). Revísala en la web."
            Write-Host "SIN CONFIRMAR #$($f.id): $($f.detalle)" -ForegroundColor Yellow
          }
        } else { $f.estado = 'nuevo' }
      } catch {
        $f.estado = 'err'; $f.detalle = Get-ErrorText $_
        Write-Host "ERROR #$($f.id): $($f.detalle)" -ForegroundColor Red
      }
      $filas += [pscustomobject]$f
      $resultados += [pscustomobject]@{ issue_id = $f.id; antes = $f.antes; despues = $f.despues
        estado = $(switch ($f.estado) { 'ok' { 'actualizada' } 'nuevo' { 'simulada' } default { "error: $($f.detalle)" } }) }
    }
    $nErr = @($filas | Where-Object { $_.estado -eq 'err' }).Count
    if ($Ejecutar) {
      Save-Json $resultados (Join-Path $PSScriptRoot "resultados\agile-$stamp.json")
      if ($nErr -eq 0) { Move-Procesado $Objetivo }
    }
    $etq = @{ nuevo = 'Se actualizará'; ok = 'Actualizada'; env = 'Enviada'; err = 'Error' }
    $html = ($filas | ForEach-Object {
      "<tr><td>$(Badge $_.estado $etq[$_.estado])$(if ($_.detalle) { "<div class='sub'>$(Enc $_.detalle)</div>" })</td><td>$(Link $_.id)</td><td>$(Enc $_.nombre)</td><td>$(Enc $_.antes)</td><td><b>$(Enc $_.despues)</b></td></tr>" }) -join ''
    $titulo = $(if ($Ejecutar) { 'Resultado: sprint y story points' } else { 'Simulación: sprint y story points' })
    $body = (Html-Encabezado $titulo $Objetivo) + (Html-Banner 'actualizar-agile' $Objetivo $nErr) +
      "<div class='tbl'><table><thead><tr><th>Estado</th><th>N°</th><th>Tarea</th><th>Antes</th><th>Después</th></tr></thead><tbody>$html</tbody></table></div>"
    Save-Vista 'actualizar-agile' $titulo $body
  }

  'cambiar-estado' {
    if (-not $Objetivo) { throw 'Indica el archivo JSON (pendientes\estados-*.json).' }
    Get-MeId | Out-Null
    $nomEstado = @{}
    foreach ($s in (Invoke-Rm GET '/issue_statuses.json').issue_statuses) { $nomEstado[[int]$s.id] = $s.name.Trim() }
    $filas = @(); $resultados = @()
    foreach ($t in (Read-JsonFile $Objetivo)) {
      $pasos = @($t.estados | Where-Object { $_ } | ForEach-Object { [int]$_ })
      $f = [ordered]@{ id = [int]$t.issue_id; nombre = ''; antes = ''; despues = ''; estado = ''; detalle = '' }
      try {
        foreach ($p in $pasos) { if (-not $nomEstado.ContainsKey($p)) { throw "El estado $p no existe en Redmine." } }
        $i = Get-Issue $f.id
        $f.nombre = $i.subject
        $f.antes = $i.status.name
        # Si ya está en el estado final no se repiten los pasos (Redmine no deja volver atrás)
        if ($pasos.Count -and [int]$i.status.id -eq $pasos[-1]) { $pasos = @() }
        $avance = $(if ($null -ne $t.avance -and "$($t.avance)" -ne '') { [int]$t.avance } else { $null })
        $f.antes = "$($i.status.name) · $($i.done_ratio)%"
        $f.despues = (@($pasos | ForEach-Object { $nomEstado[$_] }) + @($(if ($null -ne $avance) { "$avance%" }))) -join ' → '
        if (-not $f.despues) { $f.despues = '(sin cambio)' }
        if ($Ejecutar) {
          foreach ($p in $pasos) {
            Invoke-Rm PUT "/issues/$($f.id).json" @{ issue = @{ status_id = $p } } | Out-Null
            $actual = (Invoke-Rm GET "/issues/$($f.id).json").issue.status
            if ([int]$actual.id -ne $p) { throw "Redmine no aceptó pasar a '$($nomEstado[$p])': quedó en '$($actual.name)' (revisa el flujo de estados)." }
            Write-Host "#$($f.id) -> $($nomEstado[$p])" -ForegroundColor Green
          }
          if ($null -ne $avance) {
            Invoke-Rm PUT "/issues/$($f.id).json" @{ issue = @{ done_ratio = $avance } } | Out-Null
            $leido = (Invoke-Rm GET "/issues/$($f.id).json").issue.done_ratio
            if ([int]$leido -ne $avance) { throw "Redmine no aceptó el avance de $avance%: quedó en $leido% (puede que se calcule por estado)." }
            Write-Host "#$($f.id) -> $avance%" -ForegroundColor Green
          }
          $f.estado = 'ok'
        } else { $f.estado = 'nuevo' }
      } catch {
        $f.estado = 'err'; $f.detalle = Get-ErrorText $_
        Write-Host "ERROR #$($f.id): $($f.detalle)" -ForegroundColor Red
      }
      $filas += [pscustomobject]$f
      $resultados += [pscustomobject]@{ issue_id = $f.id; antes = $f.antes; despues = $f.despues
        estado = $(switch ($f.estado) { 'ok' { 'actualizada' } 'nuevo' { 'simulada' } default { "error: $($f.detalle)" } }) }
    }
    $nErr = @($filas | Where-Object { $_.estado -eq 'err' }).Count
    if ($Ejecutar) {
      Save-Json $resultados (Join-Path $PSScriptRoot "resultados\estados-$stamp.json")
      if ($nErr -eq 0) { Move-Procesado $Objetivo }
    }
    $etq = @{ nuevo = 'Se cambiará'; ok = 'Cambiada'; err = 'Error' }
    $html = ($filas | ForEach-Object {
      "<tr><td>$(Badge $_.estado $etq[$_.estado])$(if ($_.detalle) { "<div class='sub'>$(Enc $_.detalle)</div>" })</td><td>$(Link $_.id)</td><td>$(Enc $_.nombre)</td><td>$(Enc $_.antes)</td><td><b>$(Enc $_.despues)</b></td></tr>" }) -join ''
    $titulo = $(if ($Ejecutar) { 'Resultado: cambio de estado' } else { 'Simulación: cambio de estado' })
    $body = (Html-Encabezado $titulo $Objetivo) + (Html-Banner 'cambiar-estado' $Objetivo $nErr) +
      "<div class='tbl'><table><thead><tr><th>Estado</th><th>N°</th><th>Tarea</th><th>Antes</th><th>Pasos</th></tr></thead><tbody>$html</tbody></table></div>"
    Save-Vista 'cambiar-estado' $titulo $body
  }
}
