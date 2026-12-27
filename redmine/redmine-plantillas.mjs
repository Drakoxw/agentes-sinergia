// redmine-plantillas.mjs — Estilos de las vistas HTML y plantilla SQL de verificación de listas.
export const CSS = `:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2430;--muted:#5d6878;--line:#e3e7ed;--brand:#0b2545;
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
footer{color:var(--muted);font-size:12px;margin-top:28px}`;

export const JS = `document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){
var t=b.getAttribute('data-copy');function ok(){b.textContent='Copiado';setTimeout(function(){b.textContent='Copiar'},1500)}
if(navigator.clipboard){navigator.clipboard.writeText(t).then(ok,fb)}else{fb()}
function fb(){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy');ok()}catch(e){}document.body.removeChild(a)}})});`;

export const sqlListas = (hu, comentarios) => `-- HU ${hu.id} - ${hu.subject}
-- Verificación de listas (prv_listas_elementos) que usa la HU. Solo consultas SELECT: no modifican nada.
-- Córrelas en tu cliente de base de datos (DBeaver, pgAdmin) contra la base del ambiente que corresponda.
-- El agente @hu llena los <...> con las listas y valores de la HU. Si lo haces a mano, reemplázalos tú.
--
-- Líneas de la HU que mencionan listas:
${comentarios}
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
`;
