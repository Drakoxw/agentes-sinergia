#!/usr/bin/env node
// bd.mjs — Consultas de SOLO LECTURA a la base de DESARROLLO con psql o pg. Windows, Linux y macOS.
// La conexión se centraliza en el .env del kit (DB_HOST, DB_PORT, DB_DATABASE, DB_USERNAME, DB_PASSWORD).
// El .env está en .gitignore (no entra al repo). Nunca se muestra la contraseña en el chat.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline/promises';
import { spawnSync } from 'node:child_process';
import { DIR, amarillo, guardar, leerArgs, leerTexto, rojo, verde } from './redmine-comun.mjs';

const WIN = process.platform === 'win32';
const CMD = WIN ? '.\\bd.cmd' : './bd.sh';
const F_ENV = path.join(DIR, '.env');

const AYUDA = `Uso: ${CMD} <acción>

  configurar              Guarda la conexión a la base de desarrollo en el .env (te pregunta los datos; una sola vez)
  probar                  Comprueba psql, la conexión y a qué base llega
  consulta <archivo.sql>  Corre las consultas del archivo (solo lectura) y guarda <archivo>.resultado.txt

Códigos de salida: 0 bien · 1 error · 3 falta herramienta SQL (psql o pg) · 4 falta configurar · 5 no conecta · 6 consulta no permitida`;

class Fallo extends Error { constructor(codigo, msg) { super(msg); this.codigo = codigo; } }
const esProduccion = (s) => /(^|[^a-z])(prod|prd|produccion|production)([^a-z]|$)/i.test(s);

// ---------- psql ----------
function buscarPsql() {
  const exe = WIN ? 'psql.exe' : 'psql';
  const dirs = (process.env.PATH || '').split(path.delimiter).filter(Boolean);
  if (WIN) {
    const base = path.join(process.env.ProgramFiles || 'C:\\Program Files', 'PostgreSQL');
    if (fs.existsSync(base)) for (const v of fs.readdirSync(base).sort((a, b) => parseFloat(b) - parseFloat(a))) dirs.push(path.join(base, v, 'bin'));
  } else dirs.push('/opt/homebrew/opt/libpq/bin', '/usr/local/opt/libpq/bin', '/Applications/Postgres.app/Contents/Versions/latest/bin');
  const d = dirs.find((x) => fs.existsSync(path.join(x, exe)));
  if (!d) throw new Fallo(3, `No encontré psql. Instálalo con: ${WIN ? '.\\preparar.cmd -Instalar' : './preparar.sh --instalar'}`);
  return path.join(d, exe);
}

function hayPsql() { try { return buscarPsql(); } catch { return null; } }

let pgMod = null;
async function cargarPg() {
  if (pgMod) return pgMod;
  try { pgMod = await import('pg'); return pgMod; } catch { return null; }
}

function filasATexto(rows) {
  return rows.map((r) => Object.values(r).map((v) => (v == null ? '' : String(v))).join('|')).join('\n');
}

function checkConexion(s) {
  if (!s) throw new Fallo(4, `Falta configurar la base de desarrollo. En una terminal tuya (no en el chat), desde ${DIR}, ejecuta: ${CMD} configurar`);
  if (esProduccion(`${s.host} ${s.dbname}`)) throw new Fallo(6, `La conexión apunta a algo que parece producción (${s.host} / ${s.dbname}). No se consulta. Corrígela con: ${CMD} configurar`);
  if (!s.password) throw new Fallo(4, `Falta DB_PASSWORD en el .env. Ejecuta: ${CMD} configurar`);
}

async function correrPg(sentencias, cabeceras = null) {
  const s = leerServicio();
  checkConexion(s);
  const pg = await cargarPg();
  if (!pg) throw new Fallo(3, 'No encontré psql ni el paquete pg. Instala psql con preparar --instalar o corre `npm install pg` en la carpeta del kit.');
  const { Client } = pg.default ?? pg;
  const cli = new Client({ host: s.host, port: Number(s.port || 5432), database: s.dbname, user: s.user, password: s.password,
    options: '-c default_transaction_read_only=on -c statement_timeout=30000', application_name: 'kit-agentes-sinergia' });
  await cli.connect();
  let out = '', err = '';
  try {
    await cli.query('BEGIN TRANSACTION READ ONLY');
    for (let i = 0; i < sentencias.length; i++) {
      if (cabeceras) out += `${cabeceras[i]}\n`;
      try {
        const r = await cli.query(sentencias[i]);
        if (r.rows && r.rows.length) out += filasATexto(r.rows) + '\n';
      } catch (e) { err += `ERROR: ${e.message}\n`; }
    }
    await cli.query('ROLLBACK');
  } finally { await cli.end(); }
  return { out, err, servicio: s };
}

// Lee la conexión centralizada desde el .env del kit. Devuelve {host, port, dbname, user, password} o null.
function leerServicio() {
  if (!fs.existsSync(F_ENV)) return null;
  const r = {};
  for (const l of leerTexto(F_ENV).split(/\r?\n/)) {
    const m = l.match(/^\s*(DB_[A-Z_]+)\s*=\s*(.*?)\s*$/);
    if (!m) continue;
    let v = m[2];
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) v = v.slice(1, -1);
    r[m[1]] = v;
  }
  if (!r.DB_HOST || !r.DB_DATABASE || !r.DB_USERNAME) return null;
  return { host: r.DB_HOST, port: r.DB_PORT || '5432', dbname: r.DB_DATABASE, user: r.DB_USERNAME, password: r.DB_PASSWORD || '' };
}

function correr(sql) {
  const psql = buscarPsql(), s = leerServicio();
  if (!s) throw new Fallo(4, `Falta configurar la base de desarrollo. En una terminal tuya (no en el chat), desde ${DIR}, ejecuta: ${CMD} configurar`);
  if (esProduccion(`${s.host} ${s.dbname}`)) throw new Fallo(6, `La conexión apunta a algo que parece producción (${s.host} / ${s.dbname}). No se consulta. Corrígela con: ${CMD} configurar`);
  // Entorno propio: ninguna variable PG* heredada puede cambiar el destino ni el modo de solo lectura
  const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^PG/i.test(k)));
  Object.assign(env, { PGHOST: s.host, PGPORT: String(s.port || 5432), PGDATABASE: s.dbname, PGUSER: s.user, PGPASSWORD: s.password,
    PGCONNECT_TIMEOUT: '10', PGCLIENTENCODING: 'UTF8', PGAPPNAME: 'kit-agentes-sinergia',
    PGOPTIONS: '-c default_transaction_read_only=on -c statement_timeout=30000', PAGER: '', LC_MESSAGES: 'C' });
  // -w: nunca se queda esperando la contraseña. -X: ignora el psqlrc del usuario. PGDATABASE viene del env.
  const r = spawnSync(psql, ['-X', '-w', '-q', '-P', 'pager=off', '-f', '-'], { env, input: sql, encoding: 'utf8', timeout: 300000, maxBuffer: 5e7, windowsHide: true });
  if (r.error) throw new Fallo(1, `psql no terminó: ${r.error.message}`);
  const err = (r.stderr || '').trim();
  if (r.status === 2) {
    let ayuda = 'Revisa la conexión, la VPN y los datos.';
    if (/no password supplied|password authentication failed|autentifica/i.test(err)) ayuda = 'El usuario o la contraseña no son correctos.';
    else if (/could not translate host|name or service not known/i.test(err)) ayuda = 'El servidor no se encuentra: revisa el nombre o la VPN.';
    else if (/timeout|timed out|refused|no route/i.test(err)) ayuda = 'El servidor no responde: revisa la VPN, el host y el puerto.';
    else if (/database ".*" does not exist/i.test(err)) ayuda = 'La base no existe con ese nombre.';
    throw new Fallo(5, `No se pudo conectar. ${ayuda} Para cambiar los datos: ${CMD} configurar\n${err}`);
  }
  return { out: r.stdout, err, servicio: s };
}

// ---------- Validación: solo lectura, solo estructura y listas ----------
// Separa el archivo en sentencias; "limpio" es el texto sin comentarios ni literales.
export function separar(sql) {
  const res = [];
  let i = 0, texto = '', limpio = '';
  const cerrar = () => { if (limpio.trim()) res.push({ texto: texto.trim(), limpio: limpio.trim() }); texto = ''; limpio = ''; };
  while (i < sql.length) {
    const resto = sql.slice(i);
    let m;
    if ((m = resto.match(/^--[^\n]*/))) { texto += m[0]; limpio += ' '; } else if (resto.startsWith('/*')) {
      let n = 0, j = 0;
      do {
        if (resto.startsWith('/*', j)) { n++; j += 2; } else if (resto.startsWith('*/', j)) { n--; j += 2; } else j++;
      } while (n > 0 && j < resto.length);
      if (n) throw new Fallo(6, 'Hay un comentario /* sin cerrar.');
      m = [resto.slice(0, j)]; texto += m[0]; limpio += ' ';
    } else if (/^e'/i.test(resto) && !/[\w$]$/.test(limpio)) {
      m = resto.match(/^e'(?:[^'\\]|\\[\s\S]|'')*'/i);
      if (!m) throw new Fallo(6, 'Hay un texto entre comillas sin cerrar.');
      texto += m[0]; limpio += "''";
    } else if (resto[0] === "'") {
      m = resto.match(/^'(?:[^']|'')*'/);
      if (!m) throw new Fallo(6, 'Hay un texto entre comillas sin cerrar.');
      texto += m[0]; limpio += "''";
    } else if (resto[0] === '"') {
      m = resto.match(/^"((?:[^"]|"")+)"/);
      if (!m || !/^[\w$]+$/.test(m[1])) throw new Fallo(6, 'Hay un identificador entre comillas dobles que no se puede validar.');
      texto += m[0]; limpio += m[1];
    } else if ((m = resto.match(/^\$(\w*)\$/)) && !/[\w$]$/.test(limpio)) {
      const f = resto.indexOf(m[0], m[0].length);
      if (f < 0) throw new Fallo(6, 'Hay un texto $$ sin cerrar.');
      m = [resto.slice(0, f + m[0].length)]; texto += m[0]; limpio += "''";
    } else if (resto[0] === ';') { m = [';']; cerrar(); } else { m = [resto[0]]; texto += m[0]; limpio += m[0]; }
    i += m[0].length;
  }
  cerrar();
  return res;
}

const PROHIBIDAS = /\b(insert|update|delete|merge|alter|create|drop|truncate|grant|revoke|copy|call|do|execute|prepare|lock|vacuum|analyze|refresh|listen|notify|commit|rollback|begin|savepoint|into|table|set_config|setval|nextval|dblink\w*|lo_\w+|pg_read\w*|pg_ls\w*|pg_sleep\w*|pg_terminate\w*|pg_cancel\w*|pg_advisory\w*|pg_reload\w*|\w+_to_xml\w*)\b/i;
const CATALOGO = /^(pg_catalog\.)?pg_(class|namespace|attribute|attrdef|constraint|index|indexes|type|enum|description|tables|views|matviews|sequences|proc|extension)$/;
const LISTAS = /^(\w+\.)?prv_listas_(tipos|elementos)$/;
const FIN_FROM = /^(where|group|order|having|limit|offset|fetch|union|intersect|except|window|for)$/;

function tablasDe(limpio) {
  const t = limpio.toLowerCase().match(/[a-z_\u0080-\uffff][\w$\u0080-\uffff]*(?:\s*\.\s*[a-z_\u0080-\uffff][\w$\u0080-\uffff]*)*|[(),]|[^\s\w(),]+|\d+/g) ?? [];
  const tablas = [];
  // Por cada nivel de paréntesis: ¿estamos dentro de un FROM? ¿toca leer el nombre de una tabla?
  const pila = [{ from: false, espera: false }];
  for (let i = 0; i < t.length; i++) {
    const x = t[i], n = pila.at(-1);
    if (x === '(') { const espera = n.espera; n.espera = false; pila.push({ from: espera, espera, fn: !espera && /^[a-z_]/.test(t[i - 1] ?? '') && /^(extract|substring|trim|overlay|position)$/.test(t[i - 1]) }); }
    else if (x === ')') { if (pila.length > 1) pila.pop(); }
    else if (x === ',') { if (n.from) n.espera = true; }
    else if (x === 'from') { if (!n.fn && t[i - 1] !== 'distinct') { n.from = true; n.espera = true; } }
    else if (x === 'join') { n.from = true; n.espera = true; }
    else if (x === 'select' || x === 'values' || x === 'with') { n.from = false; n.espera = false; }
    else if (FIN_FROM.test(x)) { n.from = false; n.espera = false; }
    else if (n.espera && x !== 'only' && x !== 'lateral') { n.espera = false; tablas.push({ nombre: x.replace(/\s/g, ''), funcion: t[i + 1] === '(' }); }
  }
  return tablas;
}

export function validar({ limpio }) {
  if (limpio.includes('\\')) return 'los comandos de psql con \\ no están permitidos';
  if (!/^\(*\s*(select|with)\b/i.test(limpio)) return 'solo se permiten SELECT y WITH';
  const p = limpio.match(PROHIBIDAS);
  if (p) return `contiene "${p[0]}", que no se permite`;
  const cte = new Set([...limpio.toLowerCase().matchAll(/([a-z_][\w$]*)\s*(?:\([^()]*\))?\s+as\s+(?:not\s+)?(?:materialized\s*)?\(/g)].map((m) => m[1]));
  for (const { nombre, funcion } of tablasDe(limpio)) {
    if (funcion ? /^(pg_catalog\.)?(unnest|generate_series|regexp_split_to_table|string_to_table|jsonb?_\w+)$/.test(nombre) : cte.has(nombre) || nombre.startsWith('information_schema.') || CATALOGO.test(nombre) || LISTAS.test(nombre)) continue;
    return `lee "${nombre}": solo se permite la estructura (information_schema, pg_catalog) y las tablas prv_listas_*, para no leer datos de pacientes`;
  }
  return null;
}

// ---------- Acciones ----------
async function probar() {
  const sql = `SELECT current_database(), current_user, split_part(version(), ' ', 2), current_setting('transaction_read_only'),
 (SELECT count(*) FROM information_schema.tables WHERE table_name IN ('prv_listas_tipos', 'prv_listas_elementos'));`;
  let out, servicio;
  if (hayPsql()) {
    ({ out, servicio } = correr(`\\pset format unaligned\n\\pset tuples_only on\n\\pset fieldsep '|'\n${sql}\n`));
  } else {
    ({ out, servicio } = await correrPg([sql]));
  }
  const [base, usuario, version, ro, listas] = out.trim().split('|');
  if (ro !== 'on') throw new Fallo(1, 'La sesión no quedó en solo lectura; no se puede usar.');
  verde(`Conexión lista: base ${base} en ${servicio.host}:${servicio.port} · usuario ${usuario} · PostgreSQL ${version} · solo lectura`);
  if (listas === '0') amarillo('Aviso: no veo las tablas prv_listas_*. Puede ser otra base o faltarle permisos al usuario.');
}

async function consulta(objetivo) {
  if (!objetivo) throw new Fallo(1, `Indica el archivo. Ej.: ${CMD} consulta hu/78797-bd.sql`);
  const ruta = [objetivo, objetivo.replaceAll('\\', '/')].flatMap((f) => [path.resolve(f), path.resolve(DIR, f)]).find((f) => fs.existsSync(f));
  if (!ruta) throw new Fallo(1, `No existe el archivo: ${objetivo}`);
  const todas = separar(leerTexto(ruta));
  if (!todas.length) throw new Fallo(1, 'El archivo no tiene consultas.');
  const listas = [], malas = [], sinLlenar = [];
  todas.forEach((s, i) => {
    const n = i + 1;
    if (/<[a-záéíóúñ][^<>\n;=]*[\wáéíóúñ]>/i.test(s.texto.replace(/--[^\n]*/g, ''))) { sinLlenar.push(n); return; }
    const motivo = validar(s);
    if (motivo) malas.push(`  Consulta ${n}: ${motivo}.`); else listas.push({ ...s, n });
  });
  // Todo o nada: si una consulta no está permitida, no se corre ninguna
  if (malas.length) throw new Fallo(6, `No se corrió nada. Hay consultas no permitidas:\n${malas.join('\n')}`);
  if (sinLlenar.length) amarillo(`Se omiten las consultas ${sinLlenar.join(', ')}: tienen valores <…> sin llenar.`);
  if (!listas.length) throw new Fallo(1, 'No quedó ninguna consulta para correr.');
  // La transacción de solo lectura no se puede volver de escritura después de la primera consulta
  let out, err, servicio;
  if (hayPsql()) {
    const sql = `\\set ON_ERROR_ROLLBACK on\nBEGIN TRANSACTION READ ONLY;\nSELECT 1 \\g ${WIN ? 'NUL' : '/dev/null'}\n` +
      listas.map((s) => `\\echo '=== Consulta ${s.n}'\n${s.texto}\n;\n`).join('') + 'ROLLBACK;\n';
    ({ out, err, servicio } = correr(sql));
  } else {
    ({ out, err, servicio } = await correrPg(listas.map((s) => `${s.texto};`), listas.map((s) => `=== Consulta ${s.n}`)));
  }
  const texto = `Base: ${servicio.dbname} (${servicio.host}) · solo lectura\n\n${out.trim()}\n${err ? `\nErrores:\n${err}\n` : ''}`;
  console.log(texto);
  const destino = path.join(path.dirname(ruta), `${path.basename(ruta, path.extname(ruta))}.resultado.txt`);
  const rel = path.relative(DIR, destino);
  if (rel.startsWith('..') || path.isAbsolute(rel)) fs.writeFileSync(destino, texto); else guardar(texto, rel);
  const nErr = (err.match(/ERROR:/g) ?? []).length;
  console.log(`Resultado: ${destino}`);
  if (nErr) { amarillo(`${nErr} consulta(s) con error; las demás sí corrieron.`); process.exitCode = 1; }
}

function pedirClave(texto) {
  return new Promise((ok, no) => {
    const e = process.stdin; let v = '';
    process.stdout.write(texto);
    e.setRawMode(true); e.setEncoding('utf8'); e.resume();
    const fin = () => { e.setRawMode(false); e.pause(); e.off('data', leer); process.stdout.write('\n'); };
    const leer = (d) => {
      for (const c of d.replace(/\x1b\[20[01]~/g, '')) {
        if (c === '\r' || c === '\n') { fin(); return ok(v); }
        if (c === '\x03') { fin(); return no(new Fallo(1, 'Cancelado.')); }
        if (c === '\x7f' || c === '\b') v = v.slice(0, -1); else if (c >= ' ') v += c;
      }
    };
    e.on('data', leer);
  });
}

async function configurar() {
  if (!process.stdin.isTTY || !process.stdout.isTTY) {
    throw new Fallo(4, `Esto pide tu contraseña, así que lo haces tú en una terminal aparte (no en el chat):\n  cd "${DIR}"\n  ${CMD} configurar`);
  }
  if (!hayPsql() && !(await cargarPg())) throw new Fallo(3, 'No encontré psql ni el paquete pg. Instala psql con preparar --instalar o corre `npm install pg` en la carpeta del kit.');
  const antes = leerServicio() ?? {};
  console.log('Conexión a la base de DESARROLLO. Usa los mismos datos que en DBeaver o pgAdmin. Enter deja el valor entre corchetes.\n');
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  const pedir = async (nombre, def) => {
    for (;;) {
      const v = (await rl.question(`${nombre}${def ? ` [${def}]` : ''}: `)).trim() || def || '';
      if (v && !/[\s#]/.test(v)) return v;
      amarillo('Escribe un valor sin espacios.');
    }
  };
  const d = { host: await pedir('Servidor (host)', antes.host), port: await pedir('Puerto', antes.port || '5432'),
    dbname: await pedir('Base de datos', antes.dbname), user: await pedir('Usuario (mejor uno de solo lectura)', antes.user) };
  rl.close();
  if (!/^\d+$/.test(d.port)) throw new Fallo(1, 'El puerto debe ser un número.');
  if (esProduccion(`${d.host} ${d.dbname}`)) throw new Fallo(6, 'Eso parece producción. Los agentes solo usan desarrollo. No se guardó nada.');
  const clave = await pedirClave('Contraseña (no se muestra): ');
  if (!clave) throw new Fallo(1, 'La contraseña está vacía. No se guardó nada.');

  // Centraliza en .env: conserva el resto del .env y reemplaza solo las claves DB_
  const viejo = fs.existsSync(F_ENV) ? leerTexto(F_ENV) : '';
  const otras = viejo.split(/\r?\n/).filter((l) => !/^\s*DB_[A-Z_]+\s*=/.test(l)).join('\n').trimEnd();
  const nuevas = [
    '# Credenciales de la base de desarrollo (solo lectura; no subir al repo)',
    `DB_HOST=${d.host}`,
    `DB_PORT=${d.port}`,
    `DB_DATABASE=${d.dbname}`,
    `DB_USERNAME=${d.user}`,
    `DB_PASSWORD=${clave}`,
  ].join('\n');
  escribirPrivado(F_ENV, `${otras ? `${otras}\n\n` : ''}${nuevas}\n`);
  console.log(`\nGuardado en ${F_ENV} (centralizado; solo tu usuario puede leerlo).`);
  probar();
}
function escribirPrivado(ruta, texto) {
  fs.mkdirSync(path.dirname(ruta), { recursive: true });
  fs.writeFileSync(ruta, texto, { mode: 0o600 });
  if (!WIN) fs.chmodSync(ruta, 0o600); // el .env con la contraseña no debe ser legible por otros
}

try {
  const { pos } = leerArgs(process.argv.slice(2), {});
  if (!pos.length) console.log(AYUDA);
  else if (pos[0] === 'configurar') await configurar();
  else if (pos[0] === 'probar') await probar();
  else if (pos[0] === 'consulta') await consulta(pos[1]);
  else throw new Fallo(1, `Acción no válida: ${pos[0]}\n\n${AYUDA}`);
} catch (e) {
  rojo(e.message);
  process.exitCode = e.codigo ?? 1;
}