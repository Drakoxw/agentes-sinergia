#!/usr/bin/env node
// Tests de `crear-bugs` contra un Redmine simulado en local.
// Corren en una copia temporal con una clave falsa: nunca tocan el Redmine real ni el .env del kit.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SF = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'bugs-'));
for (const f of fs.readdirSync(path.join(SF, 'redmine'))) if (f.endsWith('.mjs')) fs.copyFileSync(path.join(SF, 'redmine', f), path.join(tmp, f));

const HU = { id: 38, name: 'Historia de Usuario' };
const issues = {
  100: { id: 100, subject: 'HU en HIS', project: { id: 117 }, tracker: HU, assigned_to: { id: 7, name: 'Persona Asignada' }, custom_fields: [],
    children: [{ id: 201, tracker: { id: 27 }, subject: '[CP-009] Ya reportado' }, { id: 202, tracker: { id: 21 }, subject: '[CP-001] Es una tarea' }] },
  101: { id: 101, subject: 'HU en ALERP', project: { id: 97 }, tracker: HU, custom_fields: [{ id: 7, name: 'Módulo', value: 'Nómina' }] },
  102: { id: 102, subject: 'Tarea', project: { id: 117 }, tracker: { id: 21, name: 'Tarea' } },
  201: { id: 201, subject: '[CP-009] Ya reportado', status: { name: 'DONE' } },
};
const enviados = [];
const servidor = http.createServer((req, res) => {
  let txt = '';
  req.on('data', (d) => { txt += d; });
  req.on('end', () => {
    const responder = (c, o) => { res.writeHead(c, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(o)); };
    if (req.method === 'POST') { enviados.push(JSON.parse(txt).issue); return responder(201, { issue: { id: 900 + enviados.length } }); }
    if (req.url.startsWith('/users/current')) return responder(200, { user: { id: 1, firstname: 'QA', lastname: 'Prueba' } });
    const i = issues[req.url.match(/^\/issues\/(\d+)\.json/)?.[1]];
    return i ? responder(200, { issue: i }) : responder(404, {});
  });
});
await new Promise((ok) => { servidor.listen(0, '127.0.0.1', ok); });

function correr(bugs, ...extra) {
  const archivo = path.join(tmp, 'pendientes', 'bugs-prueba.json');
  fs.mkdirSync(path.dirname(archivo), { recursive: true });
  fs.writeFileSync(archivo, JSON.stringify(bugs));
  return new Promise((ok) => {
    const p = spawn(process.execPath, [path.join(tmp, 'redmine.mjs'), 'crear-bugs', archivo, '--sin-vista', ...extra],
      { env: { ...process.env, REDMINE_URL: `http://127.0.0.1:${servidor.address().port}`, REDMINE_API_KEY: '0'.repeat(40) } });
    let out = '';
    p.stdout.on('data', (d) => { out += d; }); p.stderr.on('data', (d) => { out += d; });
    p.on('close', (codigo) => ok({ codigo, out, enPendientes: fs.existsSync(archivo) }));
  });
}
const bug = (extra = {}) => ({ hu_id: 100, cp_id: 'CP-001', subject: 'No guarda', description: 'Detalle', bloqueante: false, team: 'Vikings', ...extra });

try {
  let r = await correr([bug()]);
  assert.equal(r.codigo, 0, r.out);
  assert.match(r.out, /No se envió nada/);
  assert.equal(enviados.length, 0, 'la simulación no debe enviar');
  assert.ok(r.enPendientes);
  console.log('✓ Sin --ejecutar solo simula');

  r = await correr([bug()], '--ejecutar');
  assert.equal(r.codigo, 0, r.out);
  assert.deepEqual(enviados.pop(), { project_id: 117, tracker_id: 27, parent_issue_id: 100, subject: '[CP-001] No guarda', description: 'Detalle',
    priority_id: 2, assigned_to_id: 7, custom_fields: [{ id: 58, value: '0' }, { id: 66, value: 'Vikings' }] });
  assert.ok(!r.enPendientes, 'lo enviado pasa a procesados');
  console.log('✓ Con --ejecutar crea el bug bajo la HU');

  r = await correr([bug({ cp_id: 'CP-009' })], '--ejecutar');
  assert.equal(r.codigo, 0, r.out);
  assert.match(r.out, /YA EXISTE.*#201.*DONE/);
  assert.equal(enviados.length, 0);
  console.log('✓ No duplica un bug del mismo caso');

  r = await correr([bug({ team: '', bloqueante: undefined })], '--ejecutar');
  assert.equal(r.codigo, 1);
  assert.match(r.out, /Falta bloqueante, team/);
  r = await correr([bug({ hu_id: 101, team: undefined })], '--ejecutar');
  assert.match(r.out, /Falta asignado_a_id/);
  assert.equal(enviados.length, 0);
  console.log('✓ Los datos que faltan son error, no se inventan');

  r = await correr([bug({ hu_id: 101, team: undefined, asignado_a_id: 5, bloqueante: true })], '--ejecutar');
  assert.equal(r.codigo, 0, r.out);
  const b = enviados.pop();
  assert.equal(b.assigned_to_id, 5);
  assert.deepEqual(b.custom_fields, [{ id: 58, value: '1' }, { id: 7, value: 'Nómina' }]);
  console.log('✓ Toma el módulo de la HU');

  r = await correr([bug({ hu_id: 102 })], '--ejecutar');
  assert.match(r.out, /no una HU/);
  r = await correr([bug(), bug()]);
  assert.match(r.out, /repetido/);
  assert.equal(enviados.length, 0);
  console.log('✓ Rechaza padres que no son HU y casos repetidos');
  console.log('\n✓ Todos los tests de crear-bugs pasaron');
} finally {
  servidor.close();
  fs.rmSync(tmp, { recursive: true, force: true });
}
