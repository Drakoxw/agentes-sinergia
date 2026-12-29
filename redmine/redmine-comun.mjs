// redmine-comun.mjs — Lo que comparten redmine.mjs, panel.mjs y descubrir-redmine.mjs.
// Funciona igual en Windows, Linux y macOS. Solo necesita Node 18 o superior (sin npm install).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const DIR = path.dirname(fileURLToPath(import.meta.url));
export const Cfg = {
  // REDMINE_URL solo se usa para pruebas contra otro servidor
  BaseUrl: (process.env.REDMINE_URL || 'https://redmine.aleerp.com').replace(/\/+$/, ''),
  UserId: null, // se detecta solo con la API key
  UserName: '',
  TrackerTarea: 21, // Tarea
  TrackerBug: 27, // Bugs
  // Campos personalizados que llevan los bugs. proyecto: solo se exige en ese proyecto
  CamposBug: [
    { clave: 'bloqueante', id: 58, nombre: 'Bloqueante' },
    { clave: 'team', id: 66, nombre: 'Team', proyecto: 117 },
    { clave: 'modulo', id: 7, nombre: 'Módulo', proyecto: 97 },
  ],
  PrioridadNormal: 2, // Medio (Normal)
  ProyectoDefecto: 117, // ALE HIS
};

if (Number(process.versions.node.split('.')[0]) < 18) {
  console.error(`Necesitas Node 18 o superior (tienes ${process.versions.node}). Descárgalo de https://nodejs.org`);
  process.exit(1);
}

// ---------- Consola ----------
const conColor = process.stdout.isTTY && !process.env.NO_COLOR;
const pinta = (c) => (t) => console.log(conColor ? `\x1b[${c}m${t}\x1b[0m` : t);
export const verde = pinta(32), rojo = pinta(31), amarillo = pinta(33), cian = pinta(36), gris = pinta(90);

// ---------- API key ----------
// Orden: variable de entorno REDMINE_API_KEY y luego el archivo .env de esta carpeta.
// La clave nunca se escribe en otros archivos ni se muestra en pantalla.
const MARCADOR = 'pega_aqui_tu_api_key';
let apiKey = null;
export function cargarApiKey() {
  const envPath = path.join(DIR, '.env');
  let key = process.env.REDMINE_API_KEY || '';
  if (!key && fs.existsSync(envPath)) {
    for (const linea of leerTexto(envPath).split(/\r?\n/)) {
      const m = linea.match(/^\s*(?:export\s+)?REDMINE_API_KEY\s*=\s*(.*)$/);
      if (m) key = m[1].trim().replace(/^"+|"+$/g, '').replace(/^'+|'+$/g, '');
    }
  }
  if (!key || key === MARCADOR) {
    if (!fs.existsSync(envPath)) {
      fs.writeFileSync(envPath,
        '# Clave de acceso API de Redmine. Es personal: no la compartas ni la subas al repo.\n' +
        '# Dónde sacarla: https://redmine.aleerp.com/my/account -> Clave de acceso API -> Mostrar\n' +
        `REDMINE_API_KEY=${MARCADOR}\n`, { mode: 0o600 });
    }
    amarillo('\nNo encontré tu API key de Redmine.\n');
    console.log('  1. Entra a https://redmine.aleerp.com/my/account (Mi cuenta).');
    console.log('  2. En la columna derecha, busca "Clave de acceso API" y pulsa "Mostrar".');
    console.log('     Si no aparece, pulsa "Restablecer" para generarla.');
    console.log(`  3. Copia la clave (40 caracteres) y pégala en este archivo, en lugar de ${MARCADOR}:`);
    cian(`       ${envPath}`);
    console.log('     Debe quedar así:  REDMINE_API_KEY=0123456789abcdef...');
    console.log('  4. Guarda el archivo y vuelve a ejecutar el comando.\n');
    gris('La clave equivale a tu usuario: no la pegues en el chat ni la compartas.');
    process.exit(1);
  }
  if (!/^[0-9a-f]{40}$/i.test(key)) {
    amarillo('Aviso: la API key no tiene el formato esperado (40 caracteres hexadecimales). Revisa el .env si Redmine responde 401.');
  }
  apiKey = key;
}

// ---------- API ----------
export async function rm(metodo, ruta, cuerpo = null) {
  const headers = { 'X-Redmine-API-Key': apiKey };
  if (cuerpo) headers['Content-Type'] = 'application/json; charset=utf-8';
  let r;
  try {
    // redirect manual: la API key nunca debe seguir una redirección a otro servidor
    r = await fetch(Cfg.BaseUrl + ruta, {
      method: metodo, headers, body: cuerpo ? JSON.stringify(cuerpo) : undefined,
      redirect: 'manual', signal: AbortSignal.timeout(60000),
    });
  } catch (e) {
    const causa = e.cause?.code || e.cause?.message || e.message;
    const aviso = metodo === 'GET' ? '' : ' Antes de repetir el envío, revisa en Redmine si alcanzó a guardarse.';
    throw new Error(`No se pudo conectar con ${Cfg.BaseUrl} (${causa}). Revisa tu conexión o la VPN.${aviso}`);
  }
  const txt = await r.text();
  if (!r.ok) {
    const ayuda = { 401: ' La API key no es válida: revisa el .env.', 403: ' No tienes permiso.', 404: ' No existe o no tienes acceso.' }[r.status] ?? '';
    const err = new Error(`HTTP ${r.status}: ${txt.trim().slice(0, 2000)}${ayuda}`.replace(':  ', ': '));
    err.status = r.status;
    throw err;
  }
  if (!txt.trim()) return null;
  try { return JSON.parse(txt); } catch { throw new Error(`Redmine no respondió JSON en ${ruta.split('?')[0]}.`); }
}

export async function cargarUsuario() {
  if (!Cfg.UserId) {
    const u = (await rm('GET', '/users/current.json')).user;
    Cfg.UserId = u.id;
    Cfg.UserName = `${u.firstname ?? ''} ${u.lastname ?? ''}`.trim();
  }
  return Cfg.UserId;
}

// ---------- Utilidades ----------
export const vacio = (v) => v === null || v === undefined || `${v}` === '';
// Compara textos sin distinguir mayúsculas ni espacios en los extremos (para detectar duplicados)
export const igual = (a, b) => `${a ?? ''}`.trim().toLowerCase() === `${b ?? ''}`.trim().toLowerCase();
export const suma = (lista, campo) => lista.reduce((s, x) => s + (Number(x[campo]) || 0), 0);
const dos = (n) => String(n).padStart(2, '0');
export const fechaLocal = (d = new Date()) => `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`;
export const horaLocal = (d = new Date()) => `${dos(d.getHours())}:${dos(d.getMinutes())}`;
export const sello = (d = new Date()) => `${fechaLocal(d).replaceAll('-', '')}-${horaLocal(d).replace(':', '')}${dos(d.getSeconds())}-${String(d.getMilliseconds()).padStart(3, '0')}`;

export function esFecha(s) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(`${s}`)) return false;
  const d = new Date(`${s}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().startsWith(s);
}
export function leerTexto(ruta) { return fs.readFileSync(ruta, 'utf8').replace(/^\uFEFF/, ''); }
export function guardar(texto, ...partes) {
  const ruta = path.join(DIR, ...partes);
  fs.mkdirSync(path.dirname(ruta), { recursive: true });
  fs.writeFileSync(ruta, texto, 'utf8');
  return ruta;
}
export const guardarJson = (obj, ...partes) => guardar(JSON.stringify(obj ?? null, (k, v) => (v === undefined ? null : v), 2), ...partes);

// Abre un archivo o una URL en el navegador con la herramienta propia de cada sistema
export function abrir(destino) {
  let cmd, args, env = process.env;
  if (process.platform === 'win32') {
    // El destino va por variable de entorno para no depender de comillas ni espacios
    cmd = 'powershell.exe';
    args = ['-NoProfile', '-Command', 'Start-Process -FilePath $env:REDMINE_ABRIR'];
    env = { ...env, REDMINE_ABRIR: destino };
  } else {
    cmd = process.platform === 'darwin' ? 'open' : 'xdg-open';
    args = [destino];
  }
  const p = spawn(cmd, args, { env, detached: process.platform !== 'win32', stdio: 'ignore', windowsHide: true });
  p.on('error', () => amarillo(`No pude abrir el navegador. Ábrelo tú: ${destino}`));
  p.unref();
}

// Lee argumentos estilo "-Ejecutar" o "--ejecutar". Una opción desconocida es un error.
export function leerArgs(argv, { banderas = [], valores = [] }) {
  const pos = [], op = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!/^--?[a-z]/i.test(a)) { pos.push(a); continue; }
    const [crudo, pegado] = a.replace(/^--?/, '').split(/[=:](.*)/s);
    const n = crudo.toLowerCase().replaceAll('-', '');
    const b = banderas.find((x) => x.toLowerCase() === n);
    const v = valores.find((x) => x.toLowerCase() === n);
    if (b && pegado === undefined) op[b] = true;
    else if (v) {
      op[v] = pegado ?? argv[++i];
      if (op[v] === undefined) throw new Error(`Falta el valor de -${v}.`);
    } else throw new Error(`Opción no válida: ${a}`);
  }
  return { pos, op };
}
