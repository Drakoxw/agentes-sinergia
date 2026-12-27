#!/usr/bin/env node
// descubrir-redmine.mjs — SOLO LECTURA. Guarda en descubrimiento/ las respuestas de la API para conocer
// los IDs de Redmine (trackers, estados, actividades, sprints...). La API key nunca se escribe en los archivos.
// Uso: node descubrir-redmine.mjs [-HuId 78432] [-TareaEjemplo 78417]
import path from 'node:path';
import { DIR, cargarApiKey, guardar, guardarJson, leerArgs, rm, rojo } from './redmine-comun.mjs';

try {
  const { op } = leerArgs(process.argv.slice(2), { valores: ['HuId', 'TareaEjemplo'] });
  const hu = Number(op.HuId ?? 78432), tarea = Number(op.TareaEjemplo ?? 78417);
  if (!Number.isInteger(hu) || !Number.isInteger(tarea)) throw new Error('HuId y TareaEjemplo deben ser números.');
  cargarApiKey();
  const resumen = [];
  const traer = async (nombre, ruta) => {
    try {
      const j = await rm('GET', ruta);
      if (j?.user) delete j.user.api_key; // users/current la devuelve
      guardarJson(j, 'descubrimiento', `${nombre}.json`);
      resumen.push(`OK    ${nombre}  (${ruta})`);
      return j;
    } catch (e) {
      resumen.push(`FALLO ${nombre}  (${ruta})  ${e.status ? `HTTP ${e.status}` : e.message}`);
      return null;
    }
  };
  await traer('usuario_actual', '/users/current.json?include=memberships');
  const h = await traer('hu', `/issues/${hu}.json?include=children,relations,journals`);
  await traer('tarea_ejemplo', `/issues/${tarea}.json?include=children,relations`);
  await traer('tiempos_tarea_ejemplo', `/time_entries.json?issue_id=${tarea}&limit=10`);
  await traer('trackers', '/trackers.json');
  await traer('estados', '/issue_statuses.json');
  await traer('prioridades', '/enumerations/issue_priorities.json');
  await traer('actividades_tiempo', '/enumerations/time_entry_activities.json');
  await traer('campos_personalizados', '/custom_fields.json'); // suele requerir admin; si falla no pasa nada
  const p = h?.issue?.project?.id;
  if (p) {
    await traer('proyecto', `/projects/${p}.json?include=trackers,issue_categories,enabled_modules,issue_custom_fields`);
    await traer('miembros_proyecto', `/projects/${p}/memberships.json?limit=100`);
    await traer('versiones_proyecto', `/projects/${p}/versions.json`);
    await traer('sprints_agile', `/projects/${p}/agile_sprints.json`); // depende del plugin
    await traer('mis_tareas_abiertas', '/issues.json?assigned_to_id=me&status_id=open&limit=50');
  }
  guardar(`${resumen.join('\n')}\n`, 'descubrimiento', '_resumen.txt');
  console.log(`${resumen.join('\n')}\n\nListo. Archivos en: ${path.join(DIR, 'descubrimiento')}`);
} catch (e) {
  rojo(e.message);
  process.exitCode = 1;
}
