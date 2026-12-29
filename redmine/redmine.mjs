#!/usr/bin/env node
// redmine.mjs — Herramienta para la API REST de Redmine (redmine.aleerp.com). Windows, Linux y macOS.
// Trabaja siempre como el dueño de la API key. Necesita Node 18 o superior.
import fs from 'node:fs';
import path from 'node:path';
import {
  Cfg, DIR, abrir, amarillo, cargarApiKey, cargarUsuario, cian, esFecha, fechaLocal, guardar, guardarJson,
  horaLocal, igual, leerArgs, leerTexto, rm, rojo, sello, suma, vacio, verde,
} from './redmine-comun.mjs';
import { CSS, JS, sqlListas } from './redmine-plantillas.mjs';

// Comando y opciones propios de cada sistema
const WIN = process.platform === 'win32';
const CMD = WIN ? '.\\redmine.cmd' : './redmine.sh';
const EJECUTAR = WIN ? '-Ejecutar' : '--ejecutar';
const SIN_VISTA = WIN ? '-SinVista' : '--sin-vista';

const AYUDA = `Uso: ${CMD} <acción> [objetivo] [${EJECUTAR}] [${SIN_VISTA}] [${WIN ? '-HorasDia' : '--horas-dia'} 8]

  yo                        Muestra el usuario dueño de la API key
  mis-tareas                Tareas abiertas asignadas a ti (vista HTML)
  tiempos-dia [yyyy-MM-dd]  Lo que ya registraste ese día (por defecto hoy)
  leer-hu <id>              Descarga una HU a hu/<id>.md y .json, y las consultas de listas a hu/<id>-listas.sql
  sprints [proyecto]        Sprints Agile del proyecto
  crear-tareas <archivo>    Crea tareas hijas desde un JSON de pendientes/
  crear-bugs <archivo>      Crea bugs hijos de una HU desde pendientes/bugs-*.json (los que autorizó el usuario)
  registrar-tiempos <arch>  Registra tiempos desde un JSON de pendientes/ (issue_id o hu_id por fila)
  revisar-agile [ids]       Sprint y story points de tus tareas (o de los ids separados por coma)
  actualizar-agile <arch>   Asigna sprint y story points desde pendientes/agile-*.json
  cambiar-estado <arch>     Cambia estado y avance desde pendientes/estados-*.json

crear-tareas, crear-bugs, registrar-tiempos, actualizar-agile y cambiar-estado SIMULAN por defecto.
Para enviar de verdad, agrega ${EJECUTAR}. Con ${SIN_VISTA} no se abre el navegador.`;

let objetivo, ejecutar, sinVista, horasDia;
const stamp = sello();

// ---------- Redmine ----------
const cacheIssues = new Map();
async function issue(id, include = '') {
  const k = `${id}|${include}`;
  if (!cacheIssues.has(k)) cacheIssues.set(k, (await rm('GET', `/issues/${id}.json${include ? `?include=${include}` : ''}`)).issue);
  return cacheIssues.get(k);
}

const cacheSprints = new Map();
async function nombreSprint(proyecto, id) {
  if (!id) return '';
  if (!cacheSprints.has(`${proyecto}`)) {
    let l = [];
    try { l = (await rm('GET', `/projects/${proyecto}/agile_sprints.json`)).sprints ?? []; } catch { /* plugin no disponible */ }
    cacheSprints.set(`${proyecto}`, l);
  }
  return cacheSprints.get(`${proyecto}`).find((s) => Number(s.id) === Number(id))?.name ?? `Sprint id ${id} (no encontrado)`;
}

// Lee sprint y story points sin importar en qué propiedad los devuelva el plugin
function infoAgile(i) {
  let sid = null, sname = '', sp = null;
  for (const d of [i.agile_data, i.agile]) {
    if (!d) continue;
    sp = d.story_points ?? sp;
    if (d.agile_sprint_id) sid = d.agile_sprint_id;
    for (const s of [d.agile_sprint, d.sprint]) if (s) { sid = s.id; sname = s.name; }
  }
  for (const s of [i.agile_sprint, i.sprint]) if (s) { sid = s.id; sname = s.name; }
  return { sprint_id: sid, sprint: sname, story_points: sp ?? i.story_points ?? null };
}
const exponeAgile = (i) => ['agile_data', 'agile', 'agile_sprint', 'sprint', 'story_points'].some((p) => p in i);

// ---------- Archivos ----------
function rutaArchivo(uso) {
  if (!objetivo) throw new Error(`Indica el archivo JSON (${uso}).`);
  // Acepta rutas con \ o / en cualquier sistema, relativas a donde estás o a esta carpeta
  const formas = [objetivo, objetivo.replaceAll('\\', '/')];
  for (const f of formas) for (const base of [process.cwd(), DIR]) {
    const r = path.resolve(base, f);
    if (fs.existsSync(r)) return r;
  }
  throw new Error(`No existe el archivo: ${objetivo}`);
}
function leerFilas(ruta) {
  let d;
  try { d = JSON.parse(leerTexto(ruta)); } catch (e) { throw new Error(`El archivo ${path.basename(ruta)} no es un JSON válido: ${e.message}`); }
  return Array.isArray(d) ? d : [d];
}
function terminarEnvio(tipo, resultados, archivo, nErr) {
  if (nErr) process.exitCode = 1;
  if (!ejecutar) return;
  guardarJson(resultados, 'resultados', `${tipo}-${stamp}.json`);
  if (nErr) return;
  const dest = path.join(DIR, 'procesados', `${stamp}-${path.basename(archivo)}`);
  try { fs.renameSync(archivo, dest); } catch (e) {
    if (e.code !== 'EXDEV') throw e; // otro disco: copiar y borrar
    fs.copyFileSync(archivo, dest); fs.unlinkSync(archivo);
  }
}

// ---------- Tareas ----------
function cuerpoTarea(t, padre) {
  const i = {
    project_id: t.proyecto_id || padre.project.id, tracker_id: Cfg.TrackerTarea, parent_issue_id: padre.id,
    subject: t.subject, priority_id: Cfg.PrioridadNormal, assigned_to_id: Cfg.UserId,
  };
  for (const c of ['description', 'start_date', 'due_date', 'estimated_hours', 'status_id']) if (!vacio(t[c])) i[c] = t[c];
  if (t.sprint_id || t.story_points) {
    i.agile_data_attributes = {};
    if (t.sprint_id) i.agile_data_attributes.agile_sprint_id = t.sprint_id;
    if (t.story_points) i.agile_data_attributes.story_points = t.story_points;
  }
  return { issue: i };
}

// ---------- Bugs ----------
// Lo que falte se toma de la HU; si la HU tampoco lo tiene, es un error: hay que preguntarlo, no inventarlo.
function cuerpoBug(b, hu) {
  const faltan = [], campos = [];
  for (const c of Cfg.CamposBug) {
    if (c.proyecto && c.proyecto !== hu.project.id) continue; // ese campo no existe en este proyecto
    let v = b[c.clave];
    if (vacio(v)) v = (hu.custom_fields ?? []).find((f) => f.id === c.id)?.value;
    if (typeof v === 'boolean') v = v ? '1' : '0';
    if (!vacio(v)) campos.push({ id: c.id, value: v });
    else faltan.push(c.clave);
  }
  const asignado = b.asignado_a_id || hu.assigned_to?.id;
  if (!asignado) faltan.push('asignado_a_id');
  if (faltan.length) throw new Error(`Falta ${faltan.join(', ')}: la HU no lo tiene. Pregúntalo y agrégalo al archivo.`);
  return { issue: {
    project_id: hu.project.id, tracker_id: Cfg.TrackerBug, parent_issue_id: hu.id, subject: `[${b.cp_id}] ${b.subject}`,
    description: b.description, priority_id: b.prioridad_id || Cfg.PrioridadNormal, assigned_to_id: asignado, custom_fields: campos,
  } };
}

// Busca la tarea de una HU entre sus hijas; si no existe, la crea (solo con -Ejecutar).
const cacheTareas = new Map();
async function resolverTarea(e) {
  const clave = `${e.hu_id}|${`${e.tarea_subject ?? ''}`.trim().toLowerCase()}`;
  if (cacheTareas.has(clave)) return cacheTareas.get(clave);
  const padre = await issue(e.hu_id, 'children');
  const hijas = (padre.children ?? []).filter((h) => h.tracker?.id === Cfg.TrackerTarea);
  let sel;
  if (e.tarea_subject) sel = hijas.find((h) => igual(h.subject, e.tarea_subject));
  else if (hijas.length === 1) sel = hijas[0];
  else if (hijas.length > 1) {
    throw new Error(`La HU ${e.hu_id} tiene varias tareas (${hijas.map((h) => `#${h.id} ${h.subject}`).join('; ')}). Indica tarea_subject o issue_id.`);
  }
  const r = { id: sel?.id ?? null, creada: !sel, subject: sel?.subject ?? (e.tarea_subject || 'FRONTEND'), huSubject: padre.subject, proyecto: padre.project.id };
  if (!sel && ejecutar) {
    const t = { subject: r.subject, start_date: e.spent_on, sprint_id: e.sprint_id, estimated_hours: e.tarea_estimated_hours };
    r.id = (await rm('POST', '/issues.json', cuerpoTarea(t, padre))).issue.id;
    verde(`CREADA   tarea #${r.id} '${r.subject}' bajo la HU ${e.hu_id}`);
  }
  cacheTareas.set(clave, r);
  return r;
}

// ---------- Vista HTML ----------
const enc = (s) => `${s ?? ''}`.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const link = (id) => (id ? `<a href='${enc(Cfg.BaseUrl)}/issues/${enc(id)}' target='_blank' rel='noopener'>#${enc(id)}</a>` : '');
const badge = (tipo, texto) => `<span class='badge ${tipo}'>${enc(texto)}</span>`;
const fmt = (n) => (Number(n) || 0).toLocaleString('es-CO', { maximumFractionDigits: 2, useGrouping: false });
const sub = (html) => (html ? `<div class='sub'>${html}</div>` : '');
const tabla = (cols, filas) => `<div class='tbl'><table><thead><tr>${cols.map((c) => `<th>${c}</th>`).join('')}</tr></thead><tbody>${filas}</tbody></table></div>`;
const tarjeta = (lbl, big, extra = '') => `<div class='card'><div class='lbl'>${lbl}</div><div class='big'>${big}</div>${extra}</div>`;

function vista(nombre, titulo, cuerpo) {
  const ruta = guardar("<!doctype html><html lang='es'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>" +
    `<title>${enc(titulo)}</title><style>${CSS}</style></head><body><main>${cuerpo}` +
    `<footer>Generado por la herramienta de Redmine · ${fechaLocal()} ${horaLocal()} · ${enc(Cfg.UserName)}</footer></main><script>${JS}</script></body></html>`,
  'vista', `${nombre}-${stamp}.html`);
  cian(`Vista: ${ruta}`);
  if (!sinVista) abrir(ruta);
}
const encabezado = (titulo, archivo) => `<h1>${enc(titulo)}</h1><div class='meta'>Usuario: <b>${enc(Cfg.UserName)}</b> (id ${Cfg.UserId})` +
  `${archivo ? ` · Archivo: ${enc(path.basename(archivo))}` : ''} · Redmine: ${enc(Cfg.BaseUrl)}</div>`;
function banner(accion, archivo, errores) {
  if (!ejecutar) {
    const rel = path.relative(DIR, archivo);
    const cmd = `${CMD} ${accion} "${rel.startsWith('..') ? archivo : rel}" ${EJECUTAR}`;
    return "<div class='banner sim'><b>Simulación.</b> Todavía no se ha enviado nada a Redmine. Revisa la tabla y, si todo está bien, ejecuta este comando en la carpeta de la herramienta:</div>" +
      `<div class='cmd'><code>${enc(cmd)}</code><button data-copy='${enc(cmd)}'>Copiar</button></div>`;
  }
  if (errores) return `<div class='banner err'><b>Enviado con ${errores} error(es).</b> Revisa las filas en rojo; el archivo se queda en pendientes para corregirlo.</div>`;
  return "<div class='banner ok'><b>Enviado a Redmine.</b> Los enlaces abren cada tarea en Redmine.</div>";
}
const celdaEstado = (f, etq) => `<td>${badge(f.estado, etq[f.estado])}${sub(enc(f.detalle))}</td>`;

function tablaConsola(lista, cols) {
  if (!lista.length) { console.log('(sin resultados)'); return; }
  const txt = lista.map((x) => cols.map((c) => `${x[c] ?? ''}`));
  const w = cols.map((c, i) => Math.max(c.length, ...txt.map((r) => r[i].length)));
  const fila = (r) => r.map((v, i) => (i === r.length - 1 ? v : v.padEnd(w[i]))).join('  ');
  console.log([fila(cols), fila(w.map((n) => '-'.repeat(n))), ...txt.map(fila)].join('\n'));
}
const cuenta = (filas, estado) => filas.filter((f) => f.estado === estado).length;

// ---------- Acciones ----------
const acciones = {
  async yo() { console.log(`Usuario: ${Cfg.UserName} (id ${Cfg.UserId})`); },

  async 'mis-tareas'() {
    const r = await rm('GET', '/issues.json?assigned_to_id=me&status_id=open&sort=updated_on:desc&limit=100');
    const lista = r.issues.map((i) => ({ id: i.id, tipo: i.tracker?.name, padre: i.parent?.id ?? null, proyecto: i.project?.name,
      estado: i.status?.name, inicio: i.start_date, fin: i.due_date, nombre: i.subject }));
    guardarJson(lista, 'hu', 'mis-tareas.json');
    tablaConsola(lista, ['id', 'tipo', 'padre', 'estado', 'nombre']);
    const filas = lista.map((t) => `<tr><td>${link(t.id)}</td><td>${enc(t.tipo)}</td><td>${link(t.padre)}</td><td>${enc(t.nombre)}${sub(enc(t.proyecto))}</td>` +
      `<td>${enc(t.estado)}</td><td>${enc(t.inicio)}</td><td>${enc(t.fin)}</td></tr>`).join('');
    vista('mis-tareas', 'Mis tareas abiertas', encabezado('Mis tareas abiertas') +
      tabla(['N°', 'Tipo', 'Padre (HU)', 'Nombre', 'Estado', 'Inicio', 'Fin'], filas));
  },

  async 'tiempos-dia'() {
    const fecha = objetivo || fechaLocal();
    if (!esFecha(fecha)) throw new Error(`Fecha no válida: ${fecha}. Usa el formato yyyy-MM-dd.`);
    const r = await rm('GET', `/time_entries.json?user_id=${Cfg.UserId}&from=${fecha}&to=${fecha}&limit=100`);
    const lista = r.time_entries.map((t) => ({ id: t.id, tarea: t.issue?.id ?? null, horas: Number(t.hours), actividad: t.activity?.name, comentario: t.comments }));
    guardarJson(lista, 'hu', `tiempos-${fecha}.json`);
    tablaConsola(lista, ['id', 'tarea', 'horas', 'actividad', 'comentario']);
    const total = suma(lista, 'horas');
    console.log(`Total registrado el ${fecha}: ${fmt(total)} h`);
    let filas = '';
    for (const t of lista) {
      let i = null;
      if (t.tarea) try { i = await issue(t.tarea); } catch { /* sin acceso */ }
      filas += `<tr><td>${link(t.tarea)}${sub(enc(i?.subject))}</td><td>${link(i?.parent?.id)}</td><td class='num'>${fmt(t.horas)}</td><td>${enc(t.actividad)}</td><td>${enc(t.comentario)}</td></tr>`;
    }
    const pct = Math.min(100, Math.round((100 * total) / horasDia));
    vista(`tiempos-${fecha}`, `Tiempos ${fecha}`, encabezado(`Tiempos registrados el ${fecha}`) +
      `<div class='cards'>${tarjeta('Total del día', `${fmt(total)} h`, `${sub(`de ${fmt(horasDia)} h por día`)}<div class='bar'><i class='a' style='width:${pct}%'></i></div>`)}</div>` +
      `<h2>Detalle</h2>${tabla(['Tarea', 'HU', 'Horas', 'Actividad', 'Comentario'], filas)}`);
  },

  async 'leer-hu'() {
    if (!/^\d+$/.test(objetivo ?? '')) throw new Error('Indica el número de la HU. Ej.: ' + CMD + ' leer-hu 78432');
    const hu = (await rm('GET', `/issues/${objetivo}.json?include=children,relations,attachments`)).issue;
    guardarJson(hu, 'hu', `${objetivo}.json`);
    const campos = (hu.custom_fields ?? []).map((c) => [c.name.trim(), [c.value].flat().filter((v) => !vacio(v)).join(', ')])
      .filter(([, v]) => v).map(([n, v]) => `- **${n}**: ${v}`).join('\n');
    const hijas = (hu.children ?? []).map((h) => `- #${h.id} [${h.tracker?.name}] ${h.subject}`).join('\n');

    // Bloqueos registrados en Redmine (relaciones "bloquea" / "precede")
    const nombres = { blocks: 'bloquea a', blocked: 'bloqueada por', precedes: 'precede a', follows: 'sigue a', relates: 'relacionada con',
      duplicates: 'duplica a', duplicated: 'duplicada por', copied_to: 'copiada a', copied_from: 'copiada de' };
    const inversa = { blocks: 'blocked', precedes: 'follows', duplicates: 'duplicated', copied_to: 'copied_from' };
    const relaciones = [];
    for (const r of hu.relations ?? []) {
      const id = r.issue_id === hu.id ? r.issue_to_id : r.issue_id;
      const tipo = r.issue_to_id === hu.id ? inversa[r.relation_type] ?? r.relation_type : r.relation_type;
      let o = null;
      try { o = await issue(id); } catch { /* sin acceso */ }
      relaciones.push({ tipo, id, asunto: o?.subject ?? '', estado: o?.status?.name ?? '' });
    }
    const esBloqueo = (r) => r.tipo === 'blocked' || r.tipo === 'follows';
    const bloqueos = relaciones.filter(esBloqueo), otras = relaciones.filter((r) => !esBloqueo(r));
    const detalle = (r) => `#${r.id} ${r.asunto} (${r.estado})`;
    const txtBloqueos = bloqueos.map((r) => `- **${nombres[r.tipo]}** ${detalle(r)}`).join('\n') || '_Ninguno registrado en Redmine._';
    const txtOtras = otras.length ? `\n\nOtras relaciones:\n${otras.map((r) => `- ${nombres[r.tipo] ?? r.tipo} ${detalle(r)}`).join('\n')}` : '';

    // Posibles listas (desplegables) mencionadas en la descripción: pueden bloquear si sus elementos no existen en la base
    const patron = /(?<![\p{L}\p{N}_])(listas?|desplegables?|dropdowns?|select(or|ores)?|combos?|cat[aá]logos?|opciones)(?![\p{L}\p{N}_])/iu;
    const lineas = [...new Set(`${hu.description ?? ''}`.split(/\r?\n/).map((l) => l.trim().replace(/^[-*•]+\s*/, '')).filter((l) => l && patron.test(l)))];
    const txtListas = lineas.map((l) => `- ${l}`).join('\n') || '_No se detectaron menciones a listas en la descripción. Revisa igual el diseño en Figma._';
    guardar(sqlListas(hu, lineas.map((l) => `--   ${l}`).join('\n')), 'hu', `${objetivo}-listas.sql`);
    guardar(`# ${hu.id} - ${hu.subject}

- **Proyecto**: ${hu.project?.name} (${hu.project?.id})
- **Tracker**: ${hu.tracker?.name} · **Estado**: ${hu.status?.name}
- **Asignada a**: ${hu.assigned_to?.name ?? ''}
- **Padre (épica)**: ${hu.parent?.id ?? ''}
- **Inicio**: ${hu.start_date ?? ''} · **Fin**: ${hu.due_date ?? ''}
${campos}

## Tareas hijas
${hijas}

## Bloqueos
${txtBloqueos}${txtOtras}

## Listas y elementos (posibles bloqueos)
Líneas de la descripción que mencionan listas o desplegables. Si los elementos no existen en la base, la HU queda bloqueada.
Consultas para verificarlo: \`hu/${objetivo}-listas.sql\`.

${txtListas}

## Descripción
${hu.description ?? ''}
`, 'hu', `${objetivo}.md`);
    console.log(`HU ${objetivo} guardada en hu/${objetivo}.md, hu/${objetivo}.json y hu/${objetivo}-listas.sql`);
    if (bloqueos.length) amarillo(`Bloqueada por: ${bloqueos.map((b) => `#${b.id}`).join(', ')}`);
    if (lineas.length) amarillo(`Menciona listas en ${lineas.length} línea(s): verifica con hu/${objetivo}-listas.sql`);
  },

  async sprints() {
    const proy = objetivo || `${Cfg.ProyectoDefecto}`;
    if (!/^[\w-]+$/.test(proy)) throw new Error(`Proyecto no válido: ${proy}`);
    const lista = ((await rm('GET', `/projects/${proy}/agile_sprints.json`)).sprints ?? [])
      .map(({ id, name, start_date, end_date }) => ({ id, name, start_date, end_date }))
      .sort((a, b) => `${a.start_date ?? ''}`.localeCompare(`${b.start_date ?? ''}`));
    guardarJson(lista, 'hu', `sprints-${proy}.json`);
    tablaConsola(lista.slice(-8), ['id', 'name', 'start_date', 'end_date']);
  },

  async 'crear-tareas'() {
    const archivo = rutaArchivo('pendientes/tareas-*.json');
    const filas = [];
    for (const t of leerFilas(archivo)) {
      const f = { clave: t.clave, hu: t.parent_issue_id, huNombre: '', nombre: t.subject, inicio: t.start_date, fin: t.due_date,
        horas: t.estimated_hours, sprint: '', estado: '', detalle: '', id: null, payload: '' };
      try {
        if (!t.parent_issue_id || vacio(t.subject)) throw new Error('Falta parent_issue_id o subject.');
        const padre = await issue(t.parent_issue_id, 'children');
        f.huNombre = padre.subject;
        f.sprint = await nombreSprint(t.proyecto_id || padre.project.id, t.sprint_id);
        const existe = (padre.children ?? []).find((h) => igual(h.subject, t.subject));
        if (existe) Object.assign(f, { estado: 'dup', id: existe.id, detalle: 'La HU ya tiene una tarea con ese nombre' });
        else {
          const cuerpo = cuerpoTarea(t, padre);
          f.payload = JSON.stringify(cuerpo, null, 2);
          if (ejecutar) {
            f.id = (await rm('POST', '/issues.json', cuerpo)).issue.id;
            f.estado = 'ok';
            verde(`CREADA   ${t.clave} -> #${f.id} '${t.subject}'`);
          } else f.estado = 'nuevo';
        }
      } catch (e) {
        f.estado = 'err'; f.detalle = e.message;
        rojo(`ERROR    ${t.clave}: ${f.detalle}`);
      }
      filas.push(f);
    }
    const nErr = cuenta(filas, 'err');
    const nombre = { ok: 'creada', dup: 'ya existía', nuevo: 'simulada' };
    terminarEnvio('tareas', filas.map((f) => ({ clave: f.clave, id: f.id, subject: f.nombre, estado: nombre[f.estado] ?? `error: ${f.detalle}` })), archivo, nErr);
    const etq = { nuevo: 'Se creará', ok: 'Creada', dup: 'Ya existe', err: 'Error' };
    const html = filas.map((f) => `<tr>${celdaEstado(f, etq)}<td>${enc(f.clave)}</td><td>${link(f.hu)}${sub(enc(f.huNombre))}</td>` +
      `<td><b>${enc(f.nombre)}</b>${sub(link(f.id))}${f.payload ? `<details><summary>Ver datos que se envían</summary><pre>${enc(f.payload)}</pre></details>` : ''}</td>` +
      `<td>${enc(f.inicio)}</td><td>${enc(f.fin)}</td><td class='num'>${f.horas ? fmt(f.horas) : ''}</td><td>${enc(f.sprint)}</td></tr>`).join('');
    if (!ejecutar) console.log(`Simulación: ${cuenta(filas, 'nuevo')} por crear, ${cuenta(filas, 'dup')} ya existen, ${nErr} con error. No se envió nada.`);
    const titulo = `${ejecutar ? 'Resultado' : 'Simulación'}: creación de tareas`;
    vista('crear-tareas', titulo, encabezado(titulo, archivo) + banner('crear-tareas', archivo, nErr) +
      `<div class='cards'>${tarjeta(ejecutar ? 'Creadas' : 'Se crearán', cuenta(filas, 'nuevo') + cuenta(filas, 'ok'))}${tarjeta('Ya existen', cuenta(filas, 'dup'))}${tarjeta('Errores', nErr)}</div>` +
      `<h2>Tareas</h2>${tabla(['Estado', 'Clave', 'HU', 'Tarea', 'Inicio', 'Fin', 'Horas est.', 'Sprint'], html)}` +
      "<p class='sub'>Revisa en Redmine que cada tarea nueva quedó en el sprint: el campo de sprint del plugin Agile por API aún no está confirmado.</p>");
  },

  async 'crear-bugs'() {
    const archivo = rutaArchivo('pendientes/bugs-*.json');
    const filas = [], vistos = new Set();
    for (const b of leerFilas(archivo)) {
      const f = { hu: b.hu_id, huNombre: '', cp: b.cp_id, nombre: b.subject, asignado: '', estado: '', detalle: '', id: null, payload: '' };
      try {
        for (const c of ['hu_id', 'cp_id', 'subject', 'description']) if (vacio(b[c])) throw new Error(`Falta ${c}.`);
        const clave = `${b.hu_id}|${b.cp_id}`.toLowerCase();
        if (vistos.has(clave)) throw new Error('El caso está repetido en el archivo.');
        vistos.add(clave);
        const hu = await issue(b.hu_id, 'children');
        f.huNombre = hu.subject;
        if ([Cfg.TrackerTarea, Cfg.TrackerBug].includes(hu.tracker?.id)) throw new Error(`#${hu.id} es ${hu.tracker.name}, no una HU.`);
        const marca = `[${b.cp_id}]`.toLowerCase();
        const existe = (hu.children ?? []).find((h) => h.tracker?.id === Cfg.TrackerBug &&
          (h.subject.trim().toLowerCase().startsWith(marca) || igual(h.subject, b.subject)));
        if (existe) {
          const estado = (await issue(existe.id)).status?.name;
          Object.assign(f, { estado: 'dup', id: existe.id, detalle: `La HU ya tiene un bug de este caso (estado: ${estado})` });
          amarillo(`YA EXISTE ${b.cp_id} -> #${existe.id} (${estado})`);
        } else {
          const cuerpo = cuerpoBug(b, hu);
          f.asignado = b.asignado_a_id && b.asignado_a_id !== hu.assigned_to?.id ? `id ${b.asignado_a_id}` : hu.assigned_to.name;
          f.payload = JSON.stringify(cuerpo, null, 2);
          if (ejecutar) {
            f.id = (await rm('POST', '/issues.json', cuerpo)).issue.id;
            f.estado = 'ok';
            verde(`CREADO   ${b.cp_id} -> bug #${f.id} bajo la HU ${hu.id}: ${Cfg.BaseUrl}/issues/${f.id}`);
          } else {
            f.estado = 'nuevo';
            console.log(`SE CREARÁ ${b.cp_id} bajo la HU ${hu.id} '${hu.subject}' · asignado a ${f.asignado}\n${f.payload}`);
          }
        }
      } catch (e) {
        f.estado = 'err'; f.detalle = e.message;
        rojo(`ERROR    ${b.cp_id ?? '(sin cp_id)'}: ${f.detalle}`);
      }
      filas.push(f);
    }
    const nErr = cuenta(filas, 'err');
    const nombre = { ok: 'creado', dup: 'ya existía', nuevo: 'simulado' };
    terminarEnvio('bugs', filas.map((f) => ({ hu_id: f.hu, cp_id: f.cp, id: f.id, subject: f.nombre, estado: nombre[f.estado] ?? `error: ${f.detalle}` })), archivo, nErr);
    const etq = { nuevo: 'Se creará', ok: 'Creado', dup: 'Ya existe', err: 'Error' };
    const html = filas.map((f) => `<tr>${celdaEstado(f, etq)}<td>${link(f.hu)}${sub(enc(f.huNombre))}</td><td>${enc(f.cp)}</td>` +
      `<td><b>${enc(f.nombre)}</b>${sub(link(f.id))}${f.payload ? `<details><summary>Ver datos que se envían</summary><pre>${enc(f.payload)}</pre></details>` : ''}</td>` +
      `<td>${enc(f.asignado)}</td></tr>`).join('');
    if (!ejecutar) console.log(`Simulación: ${cuenta(filas, 'nuevo')} por crear, ${cuenta(filas, 'dup')} ya existen, ${nErr} con error. No se envió nada.`);
    const titulo = `${ejecutar ? 'Resultado' : 'Simulación'}: creación de bugs`;
    vista('crear-bugs', titulo, encabezado(titulo, archivo) + banner('crear-bugs', archivo, nErr) +
      `<div class='cards'>${tarjeta(ejecutar ? 'Creados' : 'Se crearán', cuenta(filas, 'nuevo') + cuenta(filas, 'ok'))}${tarjeta('Ya existen', cuenta(filas, 'dup'))}${tarjeta('Errores', nErr)}</div>` +
      `<h2>Bugs</h2>${tabla(['Estado', 'HU', 'Caso', 'Bug', 'Asignado a'], html)}`);
  },

  async 'registrar-tiempos'() {
    const archivo = rutaArchivo('pendientes/tiempos-*.json');
    const acts = new Map((await rm('GET', '/enumerations/time_entry_activities.json')).time_entry_activities.map((a) => [Number(a.id), a.name.trim()]));
    const tiempos = leerFilas(archivo);

    // Lo que ya está registrado en cada fecha (para duplicados y totales)
    const previos = new Map();
    for (const f of [...new Set(tiempos.map((e) => `${e.spent_on ?? ''}`))].filter(esFecha).sort()) {
      previos.set(f, (await rm('GET', `/time_entries.json?user_id=${Cfg.UserId}&from=${f}&to=${f}&limit=100`)).time_entries);
    }

    const filas = [];
    for (const e of tiempos) {
      const f = { fecha: `${e.spent_on ?? ''}`, tarea: e.issue_id ?? null, tareaNombre: '', hu: e.hu_id ?? null, huNombre: '', horas: Number(e.hours),
        actividad: '', comentario: e.comments, estado: '', detalle: '', id: null, tareaCreada: false };
      try {
        if (!acts.has(Number(e.activity_id))) throw new Error(`La actividad ${e.activity_id} no existe en Redmine.`);
        f.actividad = acts.get(Number(e.activity_id));
        if (!esFecha(f.fecha) || !(f.horas > 0)) throw new Error('Falta la fecha (yyyy-MM-dd) o las horas, o no son válidas.');

        if (e.issue_id) {
          const i = await issue(e.issue_id);
          f.tareaNombre = i.subject;
          if (i.parent) {
            f.hu = i.parent.id;
            try { f.huNombre = (await issue(i.parent.id)).subject; } catch { /* sin acceso a la HU */ }
          }
        } else if (e.hu_id) {
          const r = await resolverTarea(e);
          Object.assign(f, { tarea: r.id, tareaNombre: r.subject, huNombre: r.huSubject, tareaCreada: r.creada });
          if (r.creada) {
            const sp = await nombreSprint(r.proyecto, e.sprint_id);
            f.detalle = `${ejecutar ? 'Tarea nueva creada' : `Se creará la tarea '${r.subject}'`} · ${sp || 'sin sprint'}`;
          }
        } else throw new Error('La fila no tiene issue_id ni hu_id.');

        const dup = f.tarea && previos.get(f.fecha).find((p) => p.issue?.id === Number(f.tarea) && Number(p.hours) === f.horas && igual(p.comments, f.comentario));
        if (dup) Object.assign(f, { estado: 'dup', id: dup.id, detalle: `Ya está registrado (id ${dup.id})` });
        else if (!ejecutar) f.estado = f.tareaCreada ? 'crear' : 'nuevo';
        else {
          f.id = (await rm('POST', '/time_entries.json', { time_entry: { issue_id: f.tarea, spent_on: f.fecha, hours: f.horas,
            activity_id: Number(e.activity_id), comments: f.comentario } })).time_entry.id;
          f.estado = 'ok';
          verde(`REGISTRADO #${f.tarea} ${f.fecha} ${f.horas}h (id ${f.id})`);
        }
      } catch (err) {
        f.estado = 'err'; f.detalle = err.message;
        rojo(`ERROR    ${f.fecha} ${f.horas}h: ${f.detalle}`);
      }
      filas.push(f);
    }

    const nErr = cuenta(filas, 'err');
    const nombre = { ok: 'registrado', dup: 'ya existía', nuevo: 'simulado', crear: 'simulado (tarea por crear)' };
    terminarEnvio('tiempos', filas.map((f) => ({ hu_id: f.hu, tarea_creada: f.tareaCreada, issue_id: f.tarea, spent_on: f.fecha, hours: f.horas, id: f.id,
      estado: nombre[f.estado] ?? `error: ${f.detalle}` })), archivo, nErr);

    let cards = '';
    for (const [fecha, prev] of previos) {
      const ya = suma(prev, 'hours');
      const nuevo = suma(filas.filter((f) => f.fecha === fecha && ['nuevo', 'crear', 'ok'].includes(f.estado)), 'horas');
      const tot = ya + nuevo, base = Math.max(tot, horasDia);
      const aviso = tot > horasDia ? `<div class='warn'>Pasa de ${fmt(horasDia)} h por día</div>`
        : sub(tot < horasDia ? `Faltan ${fmt(horasDia - tot)} h para ${fmt(horasDia)} h` : 'Día completo');
      cards += tarjeta(fecha, `${fmt(tot)} h`, sub(`Ya registrado: ${fmt(ya)} h · ${ejecutar ? 'Enviado' : 'Nuevo'}: ${fmt(nuevo)} h`) +
        `<div class='bar'><i class='a' style='width:${Math.round((100 * ya) / base)}%'></i><i class='b' style='width:${Math.round((100 * nuevo) / base)}%'></i></div>${aviso}`);
      if (!ejecutar) console.log(`${fecha}: ya registrado ${fmt(ya)} h, nuevo ${fmt(nuevo)} h, total ${fmt(tot)} h`);
    }
    if (!ejecutar) console.log(`Simulación: ${filas.length - nErr - cuenta(filas, 'dup')} por registrar, ${cuenta(filas, 'dup')} ya existen, ${nErr} con error. No se envió nada.`);

    const etq = { nuevo: 'Se registrará', crear: 'Crea tarea y registra', ok: 'Registrado', dup: 'Ya existe', err: 'Error' };
    const cuerpo = [...filas].sort((a, b) => a.fecha.localeCompare(b.fecha)).map((f) => `<tr>${celdaEstado(f, etq)}<td>${enc(f.fecha)}</td>` +
      `<td>${f.tarea ? link(f.tarea) : '<i>nueva</i>'} ${enc(f.tareaNombre)}</td><td>${link(f.hu)}${sub(enc(f.huNombre))}</td><td class='num'><b>${fmt(f.horas)}</b></td>` +
      `<td>${enc(f.actividad)}</td><td>${enc(f.comentario)}</td></tr>`).join('');
    const prevHtml = [...previos].flatMap(([fecha, l]) => l.map((p) => `<tr><td>${enc(fecha)}</td><td>${link(p.issue?.id)}</td><td class='num'>${fmt(p.hours)}</td>` +
      `<td>${enc(p.activity?.name)}</td><td>${enc(p.comments)}</td></tr>`)).join('') || "<tr><td colspan='5' class='sub'>No había tiempos registrados en estas fechas.</td></tr>";
    const titulo = `${ejecutar ? 'Resultado' : 'Simulación'}: registro de tiempos`;
    vista('registrar-tiempos', titulo, encabezado(titulo, archivo) + banner('registrar-tiempos', archivo, nErr) + `<div class='cards'>${cards}</div>` +
      `<div class='legend'><span><span class='badge dup'>&nbsp;</span> ya registrado antes</span><span><span class='badge nuevo'>&nbsp;</span> ${ejecutar ? 'enviado ahora' : 'por enviar'}</span></div>` +
      `<h2>Tiempos de este archivo</h2>${tabla(['Estado', 'Fecha', 'Tarea', 'HU', 'Horas', 'Actividad', 'Comentario'], cuerpo)}` +
      `<h2>Ya registrado en Redmine ${ejecutar ? 'antes de este envío' : 'en esas fechas'}</h2>${tabla(['Fecha', 'Tarea', 'Horas', 'Actividad', 'Comentario'], prevHtml)}`);
  },

  async 'revisar-agile'() {
    let ids;
    if (objetivo) {
      ids = objetivo.split(/[,; ]+/).filter(Boolean);
      if (!ids.every((i) => /^\d+$/.test(i))) throw new Error('Los ids deben ser números separados por coma.');
    } else {
      const d = new Date(); d.setDate(d.getDate() - 30);
      ids = (await rm('GET', `/issues.json?assigned_to_id=me&status_id=*&tracker_id=${Cfg.TrackerTarea}&updated_on=%3E%3D${fechaLocal(d)}&sort=updated_on:desc&limit=100`)).issues.map((i) => i.id);
    }
    const lista = [];
    for (const id of ids) {
      const i = await issue(id, 'agile_data');
      if (!lista.length) guardarJson(i, 'descubrimiento', 'agile_issue.json');
      const a = infoAgile(i);
      lista.push({ id: i.id, padre: i.parent?.id ?? null, estado: i.status?.name, nombre: i.subject, sprint_id: a.sprint_id,
        sprint: a.sprint || await nombreSprint(i.project.id, a.sprint_id), story_points: a.story_points, horas: i.spent_hours });
    }
    guardarJson(lista, 'resultados', `agile-revision-${stamp}.json`);
    tablaConsola(lista, ['id', 'padre', 'estado', 'sprint', 'story_points', 'horas', 'nombre']);
    const filas = lista.map((t) => `<tr><td>${link(t.id)}</td><td>${link(t.padre)}</td><td>${enc(t.nombre)}</td><td>${enc(t.estado)}</td>` +
      `<td>${t.sprint ? enc(t.sprint) : badge('err', 'Sin sprint')}</td><td class='num'>${vacio(t.story_points) ? badge('err', 'Sin SP') : enc(t.story_points)}</td><td class='num'>${t.horas ? fmt(t.horas) : ''}</td></tr>`).join('');
    vista('revisar-agile', 'Sprint y story points', encabezado('Sprint y story points de mis tareas') +
      tabla(['N°', 'HU', 'Tarea', 'Estado', 'Sprint', 'Story points', 'Horas'], filas) +
      "<p class='sub'>La respuesta completa de la primera tarea quedó en descubrimiento/agile_issue.json para confirmar dónde trae Redmine el sprint y los story points.</p>");
  },

  async 'actualizar-agile'() {
    const archivo = rutaArchivo('pendientes/agile-*.json');
    const filas = [];
    for (const t of leerFilas(archivo)) {
      const f = { id: Number(t.issue_id), nombre: '', antes: '', despues: '', estado: '', detalle: '' };
      try {
        const i = await issue(f.id, 'agile_data');
        f.nombre = i.subject;
        const a = infoAgile(i);
        const conSp = !vacio(t.story_points);
        if (!t.sprint_id && !conSp) throw new Error('La fila no trae sprint_id ni story_points.');
        f.antes = exponeAgile(i) ? `${a.sprint_id ? await nombreSprint(i.project.id, a.sprint_id) : 'sin sprint'} · ${vacio(a.story_points) ? 'sin SP' : `${a.story_points} SP`}` : 'Redmine no lo muestra por API';
        f.despues = `${t.sprint_id ? await nombreSprint(i.project.id, t.sprint_id) : '(sin cambio)'} · ${conSp ? `${t.story_points} SP` : '(sin cambio)'}`;
        if (!ejecutar) f.estado = 'nuevo';
        else {
          const agile = {};
          if (t.sprint_id) agile.agile_sprint_id = t.sprint_id;
          if (conSp) agile.story_points = t.story_points;
          await rm('PUT', `/issues/${f.id}.json`, { issue: { agile_data_attributes: agile } });
          cacheIssues.delete(`${f.id}|agile_data`);
          const leida = await issue(f.id, 'agile_data'), b = infoAgile(leida);
          if (!exponeAgile(leida)) {
            f.estado = 'env'; f.detalle = 'Redmine aceptó el cambio, pero su API no devuelve el sprint ni los story points: confírmalo en el tablero Agile.';
            verde(`ENVIADA #${f.id} -> ${f.despues} (confirmar en el tablero)`);
          } else if ((!t.sprint_id || `${b.sprint_id}` === `${t.sprint_id}`) && (!conSp || Number(b.story_points) === Number(t.story_points))) {
            f.estado = 'ok';
            verde(`ACTUALIZADA #${f.id} -> ${f.despues}`);
          } else {
            f.estado = 'err'; f.detalle = `Redmine respondió sin error pero al leerla quedó: sprint ${b.sprint_id}, SP ${b.story_points}. Revísala en la web.`;
            amarillo(`SIN CONFIRMAR #${f.id}: ${f.detalle}`);
          }
        }
      } catch (e) {
        f.estado = 'err'; f.detalle = e.message;
        rojo(`ERROR #${f.id}: ${f.detalle}`);
      }
      filas.push(f);
    }
    cerrarCambios('agile', 'actualizar-agile', 'sprint y story points', 'Después',
      { nuevo: 'Se actualizará', ok: 'Actualizada', env: 'Enviada', err: 'Error' }, filas, archivo);
  },

  async 'cambiar-estado'() {
    const archivo = rutaArchivo('pendientes/estados-*.json');
    const nom = new Map((await rm('GET', '/issue_statuses.json')).issue_statuses.map((s) => [Number(s.id), s.name.trim()]));
    const filas = [];
    for (const t of leerFilas(archivo)) {
      let pasos = [t.estados ?? []].flat().map(Number);
      const f = { id: Number(t.issue_id), nombre: '', antes: '', despues: '', estado: '', detalle: '' };
      try {
        for (const p of pasos) if (!nom.has(p)) throw new Error(`El estado ${p} no existe en Redmine.`);
        const i = await issue(f.id);
        f.nombre = i.subject;
        f.antes = `${i.status.name} · ${i.done_ratio}%`;
        // Si ya está en el estado final no se repiten los pasos (Redmine no deja volver atrás)
        if (Number(i.status.id) === pasos.at(-1)) pasos = [];
        const avance = vacio(t.avance) ? null : Number(t.avance);
        if (avance !== null && !(avance >= 0 && avance <= 100)) throw new Error(`Avance no válido: ${t.avance}.`);
        f.despues = [...pasos.map((p) => nom.get(p)), ...(avance === null ? [] : [`${avance}%`])].join(' → ') || '(sin cambio)';
        if (!ejecutar) f.estado = 'nuevo';
        else {
          for (const p of pasos) {
            await rm('PUT', `/issues/${f.id}.json`, { issue: { status_id: p } });
            const actual = (await rm('GET', `/issues/${f.id}.json`)).issue.status;
            if (Number(actual.id) !== p) throw new Error(`Redmine no aceptó pasar a '${nom.get(p)}': quedó en '${actual.name}' (revisa el flujo de estados).`);
            verde(`#${f.id} -> ${nom.get(p)}`);
          }
          if (avance !== null) {
            await rm('PUT', `/issues/${f.id}.json`, { issue: { done_ratio: avance } });
            const leido = (await rm('GET', `/issues/${f.id}.json`)).issue.done_ratio;
            if (Number(leido) !== avance) throw new Error(`Redmine no aceptó el avance de ${avance}%: quedó en ${leido}% (puede que se calcule por estado).`);
            verde(`#${f.id} -> ${avance}%`);
          }
          f.estado = 'ok';
        }
      } catch (e) {
        f.estado = 'err'; f.detalle = e.message;
        rojo(`ERROR #${f.id}: ${f.detalle}`);
      }
      filas.push(f);
    }
    cerrarCambios('estados', 'cambiar-estado', 'cambio de estado', 'Pasos', { nuevo: 'Se cambiará', ok: 'Cambiada', err: 'Error' }, filas, archivo);
  },
};

function cerrarCambios(tipo, accion, nombreTitulo, colDespues, etq, filas, archivo) {
  const nErr = cuenta(filas, 'err');
  const nombre = { ok: 'actualizada', nuevo: 'simulada', env: 'enviada (confirmar en el tablero)' };
  terminarEnvio(tipo, filas.map((f) => ({ issue_id: f.id, antes: f.antes, despues: f.despues, estado: nombre[f.estado] ?? `error: ${f.detalle}` })), archivo, nErr);
  if (!ejecutar) {
    tablaConsola(filas, ['id', 'antes', 'despues', 'nombre']);
    console.log('Simulación: no se envió nada.');
  }
  const html = filas.map((f) => `<tr>${celdaEstado(f, etq)}<td>${link(f.id)}</td><td>${enc(f.nombre)}</td><td>${enc(f.antes)}</td><td><b>${enc(f.despues)}</b></td></tr>`).join('');
  const titulo = `${ejecutar ? 'Resultado' : 'Simulación'}: ${nombreTitulo}`;
  vista(accion, titulo, encabezado(titulo, archivo) + banner(accion, archivo, nErr) + tabla(['Estado', 'N°', 'Tarea', 'Antes', colDespues], html));
}

// ---------- Inicio ----------
try {
  const { pos, op } = leerArgs(process.argv.slice(2), { banderas: ['Ejecutar', 'SinVista', 'Ayuda', 'Help', 'h'], valores: ['HorasDia'] });
  const accion = pos[0]?.toLowerCase();
  if (!accion || op.Ayuda || op.Help || op.h) console.log(AYUDA);
  else if (!Object.hasOwn(acciones, accion)) throw new Error(`Acción no válida: ${pos[0]}\n\n${AYUDA}`);
  else if (pos.length > 2) throw new Error(`Sobran argumentos: ${pos.slice(2).join(' ')}. Si la ruta tiene espacios, ponla entre comillas.`);
  else {
    objetivo = pos[1]; ejecutar = !!op.Ejecutar; sinVista = !!op.SinVista;
    horasDia = Number(op.HorasDia ?? process.env.REDMINE_HORAS_DIA ?? 8);
    if (!(horasDia > 0)) throw new Error('HorasDia debe ser un número mayor que 0.');
    cargarApiKey();
    for (const d of ['hu', 'pendientes', 'resultados', 'procesados', 'vista']) fs.mkdirSync(path.join(DIR, d), { recursive: true });
    await cargarUsuario();
    await acciones[accion]();
  }
} catch (e) {
  rojo(e.message);
  process.exitCode = 1;
}
