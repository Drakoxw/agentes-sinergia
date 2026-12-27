<#
  panel.ps1 — Panel local para Redmine (redmine.aleerp.com)

  Levanta un servidor SOLO en este equipo (http://localhost:8765) y abre el panel en el navegador.
  Desde el panel: ver los tiempos de la semana, agregar tus HU, crear tus tareas y registrar
  tiempos (primero se simula, después se envía).

  Uso: doble clic en abrir-panel.bat   (o: powershell -ExecutionPolicy Bypass -File .\panel.ps1)
  Para cerrar: botón "Cerrar panel" o Ctrl+C en esta ventana.

  API key: archivo .env de esta carpeta (REDMINE_API_KEY=...) o variable de entorno REDMINE_API_KEY. Nunca se escribe en otros archivos
  ni se envía al navegador.
#>
param([int]$Puerto = 8765)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$utf8 = New-Object System.Text.UTF8Encoding($false)

$Cfg = @{ BaseUrl = 'https://redmine.aleerp.com'; TrackerTarea = 21; PrioridadNormal = 2; UserId = $null; UserName = '' }

. (Join-Path $PSScriptRoot 'cargar-api-key.ps1')
$key = Get-RedmineApiKey
$Headers = @{ 'X-Redmine-API-Key' = $key }

$Dir = $PSScriptRoot
$DatosPath = Join-Path $Dir 'panel-datos.json'
$HtmlPath = Join-Path $Dir 'panel.html'
foreach ($d in 'resultados') { New-Item -ItemType Directory -Force -Path (Join-Path $Dir $d) | Out-Null }

# ---------------- Redmine ----------------
function Invoke-Rm([string]$Metodo, [string]$Ruta, $Cuerpo = $null) {
  $p = @{ Uri = $Cfg.BaseUrl + $Ruta; Method = $Metodo; Headers = $Headers; UseBasicParsing = $true }
  if ($Cuerpo) {
    $p.Body = $utf8.GetBytes((ConvertTo-Json -InputObject $Cuerpo -Depth 10))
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
    if ($t) { return "HTTP $([int]$err.Exception.Response.StatusCode): $t" }
  } catch {}
  return $err.Exception.Message
}

function Get-Me {
  if (-not $Cfg.UserId) {
    $u = (Invoke-Rm GET '/users/current.json').user
    $Cfg.UserId = $u.id; $Cfg.UserName = "$($u.firstname) $($u.lastname)".Trim()
  }
}

$script:Actividades = $null
function Get-Actividades {
  if (-not $script:Actividades) {
    $script:Actividades = @((Invoke-Rm GET '/enumerations/time_entry_activities.json').time_entry_activities |
      Where-Object { $_.active -ne $false } | ForEach-Object { [pscustomobject]@{ id = [int]$_.id; name = $_.name.Trim() } })
  }
  return $script:Actividades
}

$SprintsCache = @{}
function Get-Sprints($proyecto) {
  if (-not $SprintsCache.ContainsKey("$proyecto")) {
    try {
      $SprintsCache["$proyecto"] = @((Invoke-Rm GET "/projects/$proyecto/agile_sprints.json").sprints |
        Sort-Object start_date | ForEach-Object { [pscustomobject]@{ id = $_.id; name = $_.name; start_date = $_.start_date; end_date = $_.end_date } })
    } catch { $SprintsCache["$proyecto"] = @() }
  }
  return $SprintsCache["$proyecto"]
}

# Trae varios issues en una sola llamada: id -> issue
function Get-IssuesMap($ids) {
  $map = @{}
  $ids = @($ids | Where-Object { $_ } | Sort-Object -Unique)
  for ($i = 0; $i -lt $ids.Count; $i += 50) {
    $lote = ($ids[$i..([math]::Min($i + 49, $ids.Count - 1))]) -join ','
    foreach ($is in (Invoke-Rm GET "/issues.json?issue_id=$lote&status_id=*&limit=100").issues) { $map["$($is.id)"] = $is }
  }
  return $map
}

# ---------------- Datos locales ----------------
function Get-Datos {
  $def = [pscustomobject]@{ hus = @(); horasDia = 8; nombreTarea = 'FRONTEND'; tareaReuniones = $null; proyecto = 117 }
  if (Test-Path $DatosPath) {
    $d = Get-Content -Raw -Encoding UTF8 $DatosPath | ConvertFrom-Json
    foreach ($p in $def.PSObject.Properties) { if ($null -eq $d.($p.Name)) { $d | Add-Member -NotePropertyName $p.Name -NotePropertyValue $p.Value -Force } }
    $d.hus = @($d.hus)
    return $d
  }
  return $def
}
function Save-Datos($d) { [IO.File]::WriteAllText($DatosPath, (ConvertTo-Json -InputObject $d -Depth 10), $utf8) }

# ---------------- Lógica ----------------
function New-TareaBody($t, $padre) {
  $issue = [ordered]@{
    project_id = $padre.project.id; tracker_id = $Cfg.TrackerTarea; parent_issue_id = $padre.id
    subject = "$($t.subject)".Trim(); priority_id = $Cfg.PrioridadNormal; assigned_to_id = $Cfg.UserId
  }
  foreach ($c in 'description', 'start_date', 'due_date', 'estimated_hours') {
    if ($null -ne $t.$c -and "$($t.$c)" -ne '') { $issue[$c] = $t.$c }
  }
  if ($t.sprint_id) { $issue.agile_data_attributes = [ordered]@{ agile_sprint_id = [int]$t.sprint_id } }
  return @{ issue = $issue }
}

function Invoke-Tarea($t, [bool]$ejecutar) {
  $padre = (Invoke-Rm GET "/issues/$($t.hu).json?include=children").issue
  $existe = $padre.children | Where-Object { $_ -and $_.subject.Trim() -eq "$($t.subject)".Trim() } | Select-Object -First 1
  $cuerpo = New-TareaBody $t $padre
  $sprint = (Get-Sprints $padre.project.id) | Where-Object { $_.id -eq [int]$t.sprint_id } | Select-Object -First 1
  $res = [ordered]@{ hu = $padre.id; huNombre = $padre.subject; subject = $cuerpo.issue.subject; sprint = $sprint.name
                     estado = ''; id = $null; detalle = ''; payload = (ConvertTo-Json -InputObject $cuerpo -Depth 10) }
  if ($existe) { $res.estado = 'dup'; $res.id = $existe.id; $res.detalle = 'La HU ya tiene una tarea con ese nombre' }
  elseif (-not $ejecutar) { $res.estado = 'nuevo' }
  else {
    try { $res.id = (Invoke-Rm POST '/issues.json' $cuerpo).issue.id; $res.estado = 'ok' }
    catch { $res.estado = 'err'; $res.detalle = Get-ErrorText $_ }
  }
  return $res
}

function Invoke-Tiempos($filas, [bool]$ejecutar) {
  $acts = @{}; foreach ($a in (Get-Actividades)) { $acts[$a.id] = $a.name }
  $filas = @($filas)
  $fechas = @($filas | ForEach-Object { "$($_.spent_on)" } | Where-Object { $_ } | Sort-Object -Unique)
  $previos = @{}
  foreach ($f in $fechas) { $previos[$f] = @((Invoke-Rm GET "/time_entries.json?user_id=$($Cfg.UserId)&from=$f&to=$f&limit=100").time_entries) }
  $map = Get-IssuesMap ($filas | ForEach-Object { $_.issue_id })
  $out = @()
  foreach ($e in $filas) {
    $r = [ordered]@{ spent_on = "$($e.spent_on)"; issue_id = $e.issue_id; tarea = ''; hu = $null; hours = [double]$e.hours
                     activity_id = $e.activity_id; actividad = ''; comments = "$($e.comments)"; estado = ''; id = $null; detalle = '' }
    try {
      if (-not $e.spent_on) { throw 'Falta la fecha.' }
      if (-not $e.hours -or [double]$e.hours -le 0) { throw 'Las horas deben ser mayores que 0.' }
      if (-not $e.issue_id) { throw 'Falta la tarea.' }
      if (-not $acts.ContainsKey([int]$e.activity_id)) { throw 'Elige una actividad.' }
      if (-not "$($e.comments)".Trim()) { throw 'Escribe un comentario.' }
      $r.actividad = $acts[[int]$e.activity_id]
      $iss = $map["$($e.issue_id)"]
      if (-not $iss) { throw "La tarea #$($e.issue_id) no existe o no tienes acceso." }
      $r.tarea = $iss.subject; $r.hu = $iss.parent.id
      $dup = $previos[$r.spent_on] | Where-Object { $_.issue.id -eq [int]$e.issue_id -and [double]$_.hours -eq $r.hours -and "$($_.comments)".Trim() -eq $r.comments.Trim() } | Select-Object -First 1
      if ($dup) { $r.estado = 'dup'; $r.id = $dup.id; $r.detalle = "Ya está registrado (id $($dup.id))" }
      elseif (-not $ejecutar) { $r.estado = 'nuevo' }
      else {
        $cuerpo = @{ time_entry = [ordered]@{ issue_id = [int]$e.issue_id; spent_on = $r.spent_on; hours = $r.hours; activity_id = [int]$e.activity_id; comments = $r.comments } }
        $r.id = (Invoke-Rm POST '/time_entries.json' $cuerpo).time_entry.id
        $r.estado = 'ok'
      }
    } catch { $r.estado = 'err'; $r.detalle = $(if ($_.Exception.Response) { Get-ErrorText $_ } else { $_.Exception.Message }) }
    $out += [pscustomobject]$r
  }
  $dias = @()
  foreach ($f in $fechas) {
    $ya = ($previos[$f] | Measure-Object -Property hours -Sum).Sum; if (-not $ya) { $ya = 0 }
    $nu = ($out | Where-Object { $_.spent_on -eq $f -and $_.estado -in 'nuevo', 'ok' } | Measure-Object -Property hours -Sum).Sum; if (-not $nu) { $nu = 0 }
    $dias += [pscustomobject]@{ fecha = $f; ya = [double]$ya; nuevo = [double]$nu }
  }
  if ($ejecutar) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    [IO.File]::WriteAllText((Join-Path $Dir "resultados\panel-tiempos-$stamp.json"), (ConvertTo-Json -InputObject @($out) -Depth 10), $utf8)
  }
  return @{ filas = @($out); dias = @($dias) }
}

function Get-Semana([string]$desde) {
  $ini = [datetime]::ParseExact($desde, 'yyyy-MM-dd', $null)
  $fin = $ini.AddDays(6).ToString('yyyy-MM-dd')
  $te = @((Invoke-Rm GET "/time_entries.json?user_id=$($Cfg.UserId)&from=$desde&to=$fin&limit=100").time_entries)
  $map = Get-IssuesMap ($te | ForEach-Object { $_.issue.id })
  $padres = Get-IssuesMap ($map.Values | ForEach-Object { $_.parent.id })
  $lista = @($te | ForEach-Object {
    $is = $map["$($_.issue.id)"]; $hu = $(if ($is) { $is.parent.id } else { $null })
    [pscustomobject]@{ id = $_.id; fecha = $_.spent_on; tarea = $_.issue.id; tareaNombre = $is.subject; hu = $hu
                       huNombre = $(if ($hu) { $padres["$hu"].subject } else { '' }); horas = [double]$_.hours
                       actividad = $_.activity.name; comentario = $_.comments } })
  return @{ desde = $desde; hasta = $fin; tiempos = $lista }
}

function Get-MisHu {
  $d = Get-Datos
  $ids = @($d.hus | ForEach-Object { [int]$_ })
  if ($ids.Count -eq 0) { return @() }
  $map = Get-IssuesMap $ids
  $mias = @()
  foreach ($id in $ids) {
    $mias += @((Invoke-Rm GET "/issues.json?parent_id=$id&assigned_to_id=me&status_id=*&limit=100").issues)
  }
  $out = @()
  foreach ($id in $ids) {
    $h = $map["$id"]
    if (-not $h) { $out += [pscustomobject]@{ id = $id; error = 'No existe o no tienes acceso' }; continue }
    $mt = @($mias | Where-Object { $_.parent.id -eq $id } | ForEach-Object {
      [pscustomobject]@{ id = $_.id; subject = $_.subject; estado = $_.status.name; cerrada = [bool]$_.status.is_closed; inicio = $_.start_date; fin = $_.due_date; estimadas = $_.estimated_hours } })
    $out += [pscustomobject]@{ id = $id; subject = $h.subject; proyecto = $h.project.name; proyectoId = $h.project.id
      estado = $h.status.name; asignada = $h.assigned_to.name; inicio = $h.start_date; fin = $h.due_date; misTareas = $mt
      sprints = @(Get-Sprints $h.project.id | Select-Object -Last 6) }
  }
  return $out
}

function Get-MisTareas {
  $r = Invoke-Rm GET "/issues.json?assigned_to_id=me&status_id=open&tracker_id=$($Cfg.TrackerTarea)&sort=updated_on:desc&limit=100"
  $padres = Get-IssuesMap ($r.issues | ForEach-Object { $_.parent.id })
  return @($r.issues | ForEach-Object { [pscustomobject]@{ id = $_.id; subject = $_.subject; hu = $_.parent.id
    huNombre = $(if ($_.parent) { $padres["$($_.parent.id)"].subject } else { '' }); proyecto = $_.project.name; estado = $_.status.name } })
}

# ---------------- Servidor ----------------
$Token = [Guid]::NewGuid().ToString('N')
$Prefijo = "http://localhost:$Puerto/"
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add($Prefijo)
try { $listener.Start() } catch { Write-Host "No se pudo abrir el puerto $Puerto. ¿El panel ya está abierto? Prueba con -Puerto 8766." -ForegroundColor Red; exit 1 }

Get-Me
Write-Host ''
Write-Host "Panel Redmine de $($Cfg.UserName) en $Prefijo" -ForegroundColor Green
Write-Host 'Deja esta ventana abierta mientras usas el panel. Para cerrar: botón "Cerrar panel" o Ctrl+C.'
Start-Process $Prefijo

function Send-Resp($ctx, [int]$code, [string]$tipo, [byte[]]$bytes) {
  $ctx.Response.StatusCode = $code
  $ctx.Response.ContentType = $tipo
  $ctx.Response.Headers['Cache-Control'] = 'no-store'
  $ctx.Response.ContentLength64 = $bytes.Length
  $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
  $ctx.Response.OutputStream.Close()
}
function Send-Json($ctx, $obj, [int]$code = 200) {
  Send-Resp $ctx $code 'application/json; charset=utf-8' ($utf8.GetBytes((ConvertTo-Json -InputObject $obj -Depth 12)))
}
function Read-Body($ctx) {
  $t = (New-Object IO.StreamReader($ctx.Request.InputStream, [Text.Encoding]::UTF8)).ReadToEnd()
  if ($t.Trim()) { return $t | ConvertFrom-Json } else { return $null }
}

$seguir = $true
while ($seguir -and $listener.IsListening) {
  $async = $listener.GetContextAsync()
  while (-not $async.AsyncWaitHandle.WaitOne(300)) { }
  $ctx = $async.GetAwaiter().GetResult()
  $req = $ctx.Request
  $ruta = $req.Url.AbsolutePath
  try {
    # Solo peticiones locales y del propio panel
    if ($req.Url.Host -ne 'localhost' -or -not $req.IsLocal) { Send-Json $ctx @{ error = 'Prohibido' } 403; continue }
    if ($ruta -eq '/' -or $ruta -eq '/index.html') {
      $html = [IO.File]::ReadAllText($HtmlPath, [Text.Encoding]::UTF8).Replace('__TOKEN__', $Token)
      Send-Resp $ctx 200 'text/html; charset=utf-8' ($utf8.GetBytes($html)); continue
    }
    if (-not $ruta.StartsWith('/api/')) { Send-Json $ctx @{ error = 'No encontrado' } 404; continue }
    if ($req.Headers['X-Panel-Token'] -ne $Token) { Send-Json $ctx @{ error = 'Token inválido. Recarga el panel.' } 403; continue }

    $q = $req.QueryString
    $m = $req.HttpMethod
    Write-Host "$(Get-Date -Format HH:mm:ss) $m $ruta" -ForegroundColor DarkGray
    switch ("$m $ruta") {
      'GET /api/inicio' {
        $d = Get-Datos
        Send-Json $ctx @{ usuario = $Cfg.UserName; userId = $Cfg.UserId; redmine = $Cfg.BaseUrl; ajustes = $d; actividades = @(Get-Actividades) }
      }
      'GET /api/semana' { Send-Json $ctx (Get-Semana $q['desde']) }
      'GET /api/mis-hu' { Send-Json $ctx @{ hus = @(Get-MisHu) } }
      'GET /api/mis-tareas' { Send-Json $ctx @{ tareas = @(Get-MisTareas) } }
      'POST /api/mis-hu' {
        $b = Read-Body $ctx; $id = [int]$b.id
        $null = (Invoke-Rm GET "/issues/$id.json").issue   # valida que exista
        $d = Get-Datos
        if (@($d.hus) -notcontains $id) { $d.hus = @($d.hus) + $id }
        Save-Datos $d; Send-Json $ctx @{ ok = $true }
      }
      'DELETE /api/mis-hu' {
        $id = [int]$q['id']; $d = Get-Datos; $d.hus = @($d.hus | Where-Object { [int]$_ -ne $id }); Save-Datos $d; Send-Json $ctx @{ ok = $true }
      }
      'POST /api/ajustes' {
        $b = Read-Body $ctx; $d = Get-Datos
        foreach ($k in 'horasDia', 'nombreTarea', 'tareaReuniones', 'proyecto') { if ($b.PSObject.Properties[$k]) { $d.$k = $b.$k } }
        Save-Datos $d; Send-Json $ctx @{ ok = $true; ajustes = $d }
      }
      'POST /api/tarea/simular' { Send-Json $ctx (Invoke-Tarea (Read-Body $ctx) $false) }
      'POST /api/tarea/crear' { Send-Json $ctx (Invoke-Tarea (Read-Body $ctx) $true) }
      'POST /api/tiempos/simular' { Send-Json $ctx (Invoke-Tiempos (Read-Body $ctx).filas $false) }
      'POST /api/tiempos/enviar' { Send-Json $ctx (Invoke-Tiempos (Read-Body $ctx).filas $true) }
      'POST /api/salir' { Send-Json $ctx @{ ok = $true }; $seguir = $false }
      default { Send-Json $ctx @{ error = "Ruta no válida: $m $ruta" } 404 }
    }
  } catch {
    $msg = $(if ($_.Exception.Response) { Get-ErrorText $_ } else { $_.Exception.Message })
    Write-Host "ERROR $ruta : $msg" -ForegroundColor Red
    try { Send-Json $ctx @{ error = $msg } 500 } catch {}
  }
}
$listener.Stop()
Write-Host 'Panel cerrado.'
