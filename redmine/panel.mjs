#!/usr/bin/env node
// panel.mjs — Panel local para Redmine. Windows, Linux y macOS (Node 18 o superior).
// Levanta un servidor SOLO en este equipo (http://localhost:8765) y abre el panel en el navegador.
// Uso: ./abrir-panel.sh [--puerto 8766] en Linux y macOS; abrir-panel.bat en Windows. Para cerrar: botón "Cerrar panel" o Ctrl+C.
// La API key nunca se envía al navegador.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { randomBytes } from 'node:crypto';
import {
  Cfg, DIR, abrir, cargarApiKey, cargarUsuario, esFecha, gris, guardarJson, horaLocal, igual, leerArgs, leerTexto, rm, rojo, sello, suma, vacio, verde,
} from './redmine-comun.mjs';

const DATOS = path.join(DIR, 'panel-datos.json');

// ---------------- Redmine ----------------
let cacheActs = null;
async function actividades() {
  cacheActs ??= (await rm('GET', '/enumerations/time_entry_activities.json')).time_entry_activities
    .filter((a) => a.active !== false).map((a) => ({ id: Number(a.id), name: a.name.trim() }));
  return cacheActs;
}

const cacheSprints = new Map();
async function sprints(proyecto) {
  if (!cacheSprints.has(proyecto)) {
    let l = [];
    try {
      l = ((await rm('GET', `/projects/${proyecto}/agile_sprints.json`)).sprints ?? [])
        .map(({ id, name, start_date, end_date }) => ({ id, name, start_date, end_date }))
        .sort((a, b) => `${a.start_date ?? ''}`.localeCompare(`${b.start_date ?? ''}`));
    } catch { /* plugin no disponible */ }
    cacheSprints.set(proyecto, l);
  }
  return cacheSprints.get(proyecto);
}

// Trae varios issues en pocas llamadas: id -> issue
async function mapaIssues(ids) {
  const u = [...new Set(ids.filter(Boolean).map(Number))].sort((a, b) => a - b), mapa = new Map();
  for (let i = 0; i < u.length; i += 50) {
    for (const x of (await rm('GET', `/issues.json?issue_id=${u.slice(i, i + 50).join(',')}&status_id=*&limit=100`)).issues) mapa.set(x.id, x);
  }
  return mapa;
}

// ---------------- Datos locales ----------------
function leerDatos() {
  const def = { hus: [], horasDia: 8, nombreTarea: 'FRONTEND', tareaReuniones: null, proyecto: 117 };
  if (!fs.existsSync(DATOS)) return def;
  const d = JSON.parse(leerTexto(DATOS));
  for (const k of Object.keys(def)) d[k] ??= def[k];
  d.hus = [d.hus].flat().map(Number);
  return d;
}
const guardarDatos = (d) => guardarJson(d, 'panel-datos.json');
function idValido(v, que = 'número') {
  const n = Number(v);
  if (!Number.isInteger(n) || n <= 0) throw new Error(`Escribe un ${que} válido.`);
  return n;
}

// ---------------- Lógica ----------------
async function tarea(t, ejecutar) {
  const padre = (await rm('GET', `/issues/${idValido(t.hu, 'número de HU')}.json?include=children`)).issue;
  const subject = `${t.subject ?? ''}`.trim();
  if (!subject) throw new Error('Escribe el nombre de la tarea.');
  const i = { project_id: padre.project.id, tracker_id: Cfg.TrackerTarea, parent_issue_id: padre.id, subject,
    priority_id: Cfg.PrioridadNormal, assigned_to_id: Cfg.UserId };
  for (const c of ['description', 'start_date', 'due_date', 'estimated_hours']) if (!vacio(t[c])) i[c] = t[c];
  if (t.sprint_id) i.agile_data_attributes = { agile_sprint_id: Number(t.sprint_id) };
  const cuerpo = { issue: i };
  const sprint = (await sprints(padre.project.id)).find((s) => s.id === Number(t.sprint_id));
  const res = { hu: padre.id, huNombre: padre.subject, subject, sprint: sprint?.name ?? null, estado: 'nuevo', id: null, detalle: '', payload: JSON.stringify(cuerpo, null, 2) };
  const existe = (padre.children ?? []).find((h) => igual(h.subject, subject));
  if (existe) Object.assign(res, { estado: 'dup', id: existe.id, detalle: 'La HU ya tiene una tarea con ese nombre' });
  else if (ejecutar) {
    try { res.id = (await rm('POST', '/issues.json', cuerpo)).issue.id; res.estado = 'ok'; } catch (e) { res.estado = 'err'; res.detalle = e.message; }
  }
  return res;
}

async function tiempos(entrada, ejecutar) {
  const filas = [entrada ?? []].flat();
  const acts = new Map((await actividades()).map((a) => [a.id, a.name]));
  const fechas = [...new Set(filas.map((f) => `${f.spent_on ?? ''}`))].filter(esFecha).sort();
  const previos = new Map();
  for (const f of fechas) previos.set(f, (await rm('GET', `/time_entries.json?user_id=${Cfg.UserId}&from=${f}&to=${f}&limit=100`)).time_entries);
  const mapa = await mapaIssues(filas.map((f) => f.issue_id));
  const out = [];
  for (const e of filas) {
    const r = { spent_on: `${e.spent_on ?? ''}`, issue_id: e.issue_id, tarea: '', hu: null, hours: Number(e.hours), activity_id: e.activity_id,
      actividad: '', comments: `${e.comments ?? ''}`, estado: '', id: null, detalle: '' };
    try {
      if (!esFecha(r.spent_on)) throw new Error('Falta la fecha.');
      if (!(r.hours > 0)) throw new Error('Las horas deben ser mayores que 0.');
      if (!e.issue_id) throw new Error('Falta la tarea.');
      if (!acts.has(Number(e.activity_id))) throw new Error('Elige una actividad.');
      if (!r.comments.trim()) throw new Error('Escribe un comentario.');
      r.actividad = acts.get(Number(e.activity_id));
      const i = mapa.get(Number(e.issue_id));
      if (!i) throw new Error(`La tarea #${e.issue_id} no existe o no tienes acceso.`);
      r.tarea = i.subject; r.hu = i.parent?.id ?? null;
      const dup = previos.get(r.spent_on).find((p) => p.issue?.id === Number(e.issue_id) && Number(p.hours) === r.hours && igual(p.comments, r.comments));
      if (dup) Object.assign(r, { estado: 'dup', id: dup.id, detalle: `Ya está registrado (id ${dup.id})` });
      else if (!ejecutar) r.estado = 'nuevo';
      else {
        r.id = (await rm('POST', '/time_entries.json', { time_entry: { issue_id: Number(e.issue_id), spent_on: r.spent_on, hours: r.hours,
          activity_id: Number(e.activity_id), comments: r.comments } })).time_entry.id;
        r.estado = 'ok';
      }
    } catch (err) { r.estado = 'err'; r.detalle = err.message; }
    out.push(r);
  }
  const dias = fechas.map((f) => ({ fecha: f, ya: suma(previos.get(f), 'hours'),
    nuevo: suma(out.filter((r) => r.spent_on === f && ['nuevo', 'ok'].includes(r.estado)), 'hours') }));
  if (ejecutar) guardarJson(out, 'resultados', `panel-tiempos-${sello()}.json`);
  return { filas: out, dias };
}

async function semana(desde) {
  if (!esFecha(desde)) throw new Error('Fecha no válida.');
  const d = new Date(`${desde}T00:00:00Z`); d.setUTCDate(d.getUTCDate() + 6);
  const hasta = d.toISOString().slice(0, 10);
  const te = (await rm('GET', `/time_entries.json?user_id=${Cfg.UserId}&from=${desde}&to=${hasta}&limit=100`)).time_entries;
  const mapa = await mapaIssues(te.map((t) => t.issue?.id));
  const padres = await mapaIssues([...mapa.values()].map((i) => i.parent?.id));
  return { desde, hasta, tiempos: te.map((t) => {
    const i = mapa.get(t.issue?.id), hu = i?.parent?.id ?? null;
    return { id: t.id, fecha: t.spent_on, tarea: t.issue?.id ?? null, tareaNombre: i?.subject ?? null, hu, huNombre: padres.get(hu)?.subject ?? '',
      horas: Number(t.hours), actividad: t.activity?.name, comentario: t.comments };
  }) };
}

async function misHu() {
  const ids = leerDatos().hus, mapa = await mapaIssues(ids), out = [];
  for (const id of ids) {
    const h = mapa.get(id);
    if (!h) { out.push({ id, error: 'No existe o no tienes acceso' }); continue; }
    const mias = (await rm('GET', `/issues.json?parent_id=${id}&assigned_to_id=me&status_id=*&limit=100`)).issues.filter((x) => x.parent?.id === id);
    out.push({ id, subject: h.subject, proyecto: h.project?.name, proyectoId: h.project?.id, estado: h.status?.name, asignada: h.assigned_to?.name ?? null,
      inicio: h.start_date, fin: h.due_date,
      misTareas: mias.map((x) => ({ id: x.id, subject: x.subject, estado: x.status?.name, cerrada: !!x.status?.is_closed, inicio: x.start_date, fin: x.due_date, estimadas: x.estimated_hours })),
      sprints: (await sprints(h.project.id)).slice(-6) });
  }
  return out;
}

async function misTareas() {
  const l = (await rm('GET', `/issues.json?assigned_to_id=me&status_id=open&tracker_id=${Cfg.TrackerTarea}&sort=updated_on:desc&limit=100`)).issues;
  const padres = await mapaIssues(l.map((i) => i.parent?.id));
  return l.map((i) => ({ id: i.id, subject: i.subject, hu: i.parent?.id ?? null, huNombre: padres.get(i.parent?.id)?.subject ?? '', proyecto: i.project?.name, estado: i.status?.name }));
}

// ---------------- Servidor ----------------
const rutas = {
  'GET /api/inicio': async () => ({ usuario: Cfg.UserName, userId: Cfg.UserId, redmine: Cfg.BaseUrl, ajustes: leerDatos(), actividades: await actividades() }),
  'GET /api/semana': (q) => semana(q.get('desde')),
  'GET /api/mis-hu': async () => ({ hus: await misHu() }),
  'GET /api/mis-tareas': async () => ({ tareas: await misTareas() }),
  'POST /api/mis-hu': async (q, b) => {
    const id = idValido(b.id, 'número de HU');
    await rm('GET', `/issues/${id}.json`); // valida que exista
    const d = leerDatos();
    if (!d.hus.includes(id)) d.hus.push(id);
    guardarDatos(d);
    return { ok: true };
  },
  'DELETE /api/mis-hu': async (q) => {
    const d = leerDatos();
    d.hus = d.hus.filter((h) => h !== Number(q.get('id')));
    guardarDatos(d);
    return { ok: true };
  },
  'POST /api/ajustes': async (q, b) => {
    const d = leerDatos();
    for (const k of ['horasDia', 'nombreTarea', 'tareaReuniones', 'proyecto']) if (k in b) d[k] = b[k];
    guardarDatos(d);
    return { ok: true, ajustes: d };
  },
  'POST /api/tarea/simular': (q, b) => tarea(b, false),
  'POST /api/tarea/crear': (q, b) => tarea(b, true),
  'POST /api/tiempos/simular': (q, b) => tiempos(b.filas, false),
  'POST /api/tiempos/enviar': (q, b) => tiempos(b.filas, true),
  'POST /api/salir': async () => ({ ok: true }),
};

async function leerCuerpo(req) {
  const partes = []; let n = 0;
  for await (const c of req) { if ((n += c.length) > 5e6) throw new Error('Petición demasiado grande.'); partes.push(c); }
  const t = Buffer.concat(partes).toString('utf8');
  return t.trim() ? JSON.parse(t) : {};
}

async function main() {
  const { op } = leerArgs(process.argv.slice(2), { banderas: ['SinVista'], valores: ['Puerto'] });
  const puerto = Number(op.Puerto ?? 8765);
  if (!Number.isInteger(puerto) || puerto < 1 || puerto > 65535) throw new Error('El puerto no es válido.');
  cargarApiKey();
  await cargarUsuario();
  const token = randomBytes(16).toString('hex');
  // Una petición a la vez: así un doble clic en "Enviar" encuentra lo ya registrado y no lo duplica
  let cola = Promise.resolve();

  const servidor = http.createServer((req, res) => {
    const enviar = (codigo, cuerpo, tipo = 'application/json; charset=utf-8') => {
      res.writeHead(codigo, { 'Content-Type': tipo, 'Cache-Control': 'no-store' });
      res.end(typeof cuerpo === 'string' ? cuerpo : JSON.stringify(cuerpo, (k, v) => (v === undefined ? null : v)));
    };
    // Solo peticiones del propio panel (el servidor solo escucha en 127.0.0.1)
    if (req.headers.host !== `localhost:${puerto}`) return enviar(403, { error: 'Prohibido' });
    const url = new URL(req.url, `http://localhost:${puerto}`), ruta = url.pathname;
    if (ruta === '/' || ruta === '/index.html') {
      return enviar(200, leerTexto(path.join(DIR, 'panel.html')).replaceAll('__TOKEN__', token), 'text/html; charset=utf-8');
    }
    if (!ruta.startsWith('/api/')) return enviar(404, { error: 'No encontrado' });
    if (req.headers['x-panel-token'] !== token) return enviar(403, { error: 'Token inválido. Recarga el panel.' });
    const clave = `${req.method} ${ruta}`;
    if (!Object.hasOwn(rutas, clave)) return enviar(404, { error: `Ruta no válida: ${clave}` });
    gris(`${horaLocal()} ${clave}`);
    cola = cola.then(async () => {
      try {
        enviar(200, await rutas[clave](url.searchParams, await leerCuerpo(req)));
        if (ruta === '/api/salir') { servidor.close(() => console.log('Panel cerrado.')); servidor.closeIdleConnections?.(); setTimeout(() => process.exit(0), 500).unref(); }
      } catch (e) {
        rojo(`ERROR ${ruta}: ${e.message}`);
        if (!res.headersSent) enviar(500, { error: e.message });
      }
    });
  });
  servidor.on('error', (e) => {
    rojo(e.code === 'EADDRINUSE' ? `No se pudo abrir el puerto ${puerto}. ¿El panel ya está abierto? Prueba con ${process.platform === 'win32' ? '-Puerto' : '--puerto'} 8766.` : e.message);
    process.exitCode = 1;
  });
  servidor.listen(puerto, '127.0.0.1', () => {
    const url = `http://localhost:${puerto}/`;
    verde(`\nPanel Redmine de ${Cfg.UserName} en ${url}`);
    console.log('Deja esta ventana abierta mientras usas el panel. Para cerrar: botón "Cerrar panel" o Ctrl+C.');
    if (!op.SinVista) abrir(url);
  });
}

main().catch((e) => { rojo(e.message); process.exitCode = 1; });
