from pathlib import Path
#!/usr/bin/env python3
"""Genera diagramas drawio HTML para los flujos de trabajo @sinergia-manager y @sinergia-flujo.

Lee los SKILL.md de cada agente, extrae las fases/etapas del workflow y produce
un archivo .drawio.html en el mismo formato que Diagrama_Synappta_Inmoviliaria.drawio.html.

Uso: python docs/diagramas/generar_diagramas.py
Salida: Diagrama_Manager.drawio.html y Diagrama_Flujo_HU.drawio.html en la raíz.
Exit: 0 si generó ambos; 1 si algún SKILL.md no se encontró o no tiene fases.
"""
import os
import re
import html
import json
import sys

SF = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AGENTES = os.path.join(SF, 'src', 'agentes')
DIAGRAMAS = os.path.join(SF, 'docs', 'diagramas')

# Estilo del diagrama de referencia (Diagrama_Synappta_Inmoviliaria.drawio.html)
NODE_STYLE_VIBRANT = (
    "whiteSpace=wrap;html=1;labelBackgroundColor=none;fillColor=#09555B;"
    "strokeColor=light-dark(#BAC8D3,#FF0080);fontColor=#EEEEEE;arcSize=200;"
    "absoluteArcSize=0;imageAspect=0;spacingLeft=10;spacingRight=10;strokeWidth=5;"
)
APPROVAL_STYLE_VIBRANT = (
    "whiteSpace=wrap;html=1;labelBackgroundColor=none;fillColor=#8B0000;"
    "strokeColor=light-dark(#BAC8D3,#FF0080);fontColor=#EEEEEE;arcSize=200;"
    "absoluteArcSize=0;imageAspect=0;spacingLeft=10;spacingRight=10;strokeWidth=5;"
)
EDGE_STYLE_VIBRANT = (
    "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;"
    "strokeColor=#0B4D6A;fontFamily=Helvetica;fontSize=12;fontColor=#EEEEEE;"
    "labelBackgroundColor=none;"
)


# Estilos mejorados para los diagramas
NODE_STYLE_VIBRANT_VIBRANT = (
    "whiteSpace=wrap;html=1;labelBackgroundColor=none;"
    "fillColor=#09555B;strokeColor=light-dark(#BAC8D3,#FF0080);"
    "fontColor=#EEEEEE;arcSize=200;absoluteArcSize=0;imageAspect=0;"
    "spacingLeft=10;spacingRight=10;strokeWidth=5;"
    "shadowColor=#000000;shadowOpacity=0.3;shadowDistance=3;"
    "gradientColor=#0B4D6A;gradientDirection=vertical;"
)

APPROVAL_STYLE_VIBRANT_VIBRANT = (
    "whiteSpace=wrap;html=1;labelBackgroundColor=none;"
    "fillColor=#8B0000;strokeColor=light-dark(#BAC8D3,#FF0080);"
    "fontColor=#EEEEEE;arcSize=200;absoluteArcSize=0;imageAspect=0;"
    "spacingLeft=10;spacingRight=10;strokeWidth=5;"
    "shadowColor=#000000;shadowOpacity=0.3;shadowDistance=3;"
    "gradientColor=#B22222;gradientDirection=vertical;"
)

EDGE_STYLE_VIBRANT_VIBRANT = (
    "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;"
    "strokeColor=#0B4D6A;fontFamily=Helvetica;fontSize=12;fontColor=#EEEEEE;"
    "labelBackgroundColor=none;strokeWidth=3;"
    "shadowColor=#000000;shadowOpacity=0.2;"
)


# Estilos para swimlane flowchart (como Flujo analisis IA V2.drawio)
SWIMLANE_HUMAN = (
    "swimlane;horizontal=0;startSize=40;html=1;whiteSpace=wrap;"
    "fillColor=#1F3A5F;fontColor=#FFFFFF;strokeColor=#1F3A5F;"
    "swimlaneFillColor=#EAF1FB;fontStyle=1;fontSize=13;"
)

SWIMLANE_IA = (
    "swimlane;horizontal=0;startSize=40;html=1;whiteSpace=wrap;"
    "fillColor=#09555B;fontColor=#FFFFFF;strokeColor=#09555B;"
    "swimlaneFillColor=#E0F2F1;fontStyle=1;fontSize=13;"
)


# Nuevos colores para diferenciar tipos de nodos
NODE_HUMAN = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#FCD34D;"  # Ámbar/amarillo
    "strokeColor=#F59E0B;strokeWidth=2;fontColor=#1F2937;"
)



NODE_IA = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#09555B;"
    "strokeColor=#0B4D6A;strokeWidth=2;fontColor=#FFFFFF;"
)

DECISION = (
    "rhombus;html=1;whiteSpace=wrap;fillColor=#EF4444;"  # Rojo
    "strokeColor=#DC2626;strokeWidth=2;fontColor=#FFFFFF;"
    "fontSize=14;fontStyle=1;spacing=12;"
)



CYCLE_EDGE = (
    "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;"
    "strokeColor=#E67E00;fontFamily=Helvetica;fontSize=12;fontColor=#EEEEEE;"
    "labelBackgroundColor=none;dashed=1;strokeWidth=2;"
)

OUTPUT_NODE = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#10B981;"  # Verde
    "strokeColor=#059669;strokeWidth=2;fontColor=#FFFFFF;"
)




# Estilos para la leyenda (coinciden con los colores del diagrama)
LEGEND_HUMAN_QA = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#FCD34D;"  # Ámbar/amarillo (NODE_HUMAN)
    "strokeColor=#F59E0B;strokeWidth=2;fontColor=#1F2937;fontSize=13;"
)

LEGEND_HUMAN_DEV = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#FCD34D;"  # Ámbar/amarillo (NODE_HUMAN)
    "strokeColor=#F59E0B;strokeWidth=2;fontColor=#1F2937;fontSize=13;"
)

LEGEND_IA = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#09555B;"  # Turquesa (NODE_IA)
    "strokeColor=#0B4D6A;strokeWidth=2;fontColor=#FFFFFF;fontSize=12;"
)

LEGEND_DECISION = (
    "rhombus;html=1;whiteSpace=wrap;fillColor=#EF4444;"  # Rojo (DECISION)
    "strokeColor=#DC2626;strokeWidth=2;fontColor=#FFFFFF;fontSize=12;"
)

LEGEND_CYCLE = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#10B981;"  # Verde (OUTPUT_NODE)
    "strokeColor=#059669;strokeWidth=2;fontColor=#FFFFFF;fontSize=12;"
)

LEGEND_OUTPUT = (
    "rounded=1;html=1;whiteSpace=wrap;fillColor=#09555B;"  # Turquesa (NODE_IA - salida)
    "strokeColor=#0B4D6A;strokeWidth=2;fontColor=#FFFFFF;fontSize=12;"
)

# Parsing de decisiones y ciclos
DECISION_PATTERNS = [
    r'(?:Líder|PO|Analista).*aprueba',
    r'(?:¿|\?)Requiere ajustes',
    r'(?:¿|\?)Criterios de salida cumplidos',
]

CYCLE_PATTERNS = [
    r'CICLO \d+',
    r'inicia ciclo',
    r'pasa a (?:QA|desarrollo)',
]

def parse_decisions_and_cycles(steps):
    """Detecta decisiones y ciclos en los pasos."""
    decisions = []
    cycles = []
    
    for i, step in enumerate(steps):
        # Detectar decisiones (nodos con approval=True)
        if step.get('approval', False):
            decisions.append({'step': i, 'type': 'decision', 'label': step['title']})
        
        # Detectar ciclos (patrones específicos)
        for pattern in CYCLE_PATTERNS:
            if re.search(pattern, step['title'], re.IGNORECASE):
                cycles.append({'step': i, 'type': 'cycle', 'label': step['title']})
    
    return decisions, cycles

def extract_body(text, start, end, max_bullets=3):
    """Extrae los primeros bullets del cuerpo entre start y end."""
    body = text[start:end].strip()
    bullets = []
    for line in body.split('\n'):
        line = line.strip()
        if line.startswith('- ') or line.startswith('* '):
            bullets.append(line[2:].strip())
        elif line.startswith('|') or line.startswith('>'):
            continue
        if len(bullets) >= max_bullets:
            break
    return bullets


# Pre-steps para el diagrama de manager
PRE_STEPS = [
    ("Rutas del desarrollador", "Este agente no asume rutas: cada desarrollador tiene las suyas."),
    ("Mapa de impacto multi-repo", "Una HU o épica puede necesitar o afectar más de un proyecto/repositorio."),
    ("Repositorios del ecosistema", "Los 21 proyectos del ecosistema, con su alcance en código."),
    ("Antes de tocar código", "Ramas, contratos API e información de la HU por rol."),
    ("Herramientas que necesita", "Node, git, psql, Java, Chrome, clave de Redmine, conexión a la base de desarrollo."),
]

def parse_manager(skill_path):
    """Parsea el SKILL.md de manager: pre-steps + Fases 1-5, detectando puntos de aprobación."""
    with open(skill_path, encoding='utf-8') as f:
        text = f.read()

    steps = []

    # Pre-steps (secciones ## antes de las fases)
    for title, desc in PRE_STEPS:
        steps.append({
            'title': title,
            'body': desc,
            'bullets': [],
            'approval': False,
        })

    # Fases: ### Fase N — Título
    matches = list(re.finditer(r'### Fase (\d+) — (.+?)\n', text))
    for match in matches:
        fase_num = match.group(1)
        fase_title = match.group(2)
        
        # Detectar si es un punto de aprobación (basado en el texto)
        is_approval = 'aprobación' in fase_title.lower() or 'Aprobación' in fase_title
        
        # Encontrar el contenido de la fase
        fase_start = match.end()
        next_fase = text.find('### Fase', fase_start)
        if next_fase == -1:
            next_fase = text.find('## ', fase_start)
        if next_fase == -1:
            next_fase = len(text)
        
        fase_content = text[fase_start:next_fase]
        
        # Extraer los pasos dentro de la fase
        step_pattern = r'\d+\.\s+(.+?)(?=\n\d+\.|\n$)'
        step_matches = re.findall(step_pattern, fase_content)
        
        if step_matches:
            # Hay pasos numerados
            for step_text in step_matches:
                steps.append({
                    'title': step_text.strip(),
                    'bullets': [],
                    'body': '',
                    'approval': is_approval
                })
        else:
            # No hay pasos numerados, extraer el contenido completo como un paso
            # Limpiar el contenido (eliminar el título de la fase)
            content_lines = fase_content.split('\n')
            content_text = '\n'.join(content_lines[1:])  # Eliminar la primera línea (título)
            content_text = content_text.strip()
            
            if content_text:
                steps.append({
                    'title': fase_title,
                    'bullets': [],
                    'body': content_text[:200],  # Limitar a 200 caracteres
                    'approval': is_approval
                })

    return steps

def parse_flujo(skill_path):
    """Extrae los pasos del flujo-hu, incluyendo puntos de aprobación (🔒)."""
    text = Path(skill_path).read_text(encoding='utf-8')
    steps = []
    
    # Extraer las etapas con sus títulos
    etapa_pattern = r'## Etapa (\d+) — (.+?)\n'
    etapa_matches = re.findall(etapa_pattern, text)
    
    # Para cada etapa, extraer los pasos dentro de ella
    for etapa_num, etapa_title in etapa_matches:
        # Detectar si es un punto de aprobación (🔒)
        is_approval = '🔒' in etapa_title
        
        # Encontrar el contenido de la etapa
        etapa_start = text.find(f'## Etapa {etapa_num} — {etapa_title}')
        if etapa_start == -1:
            continue
        
        # Encontrar el fin de la etapa (siguiente ## o ## )
        next_etapa = text.find('## Etapa', etapa_start + 1)
        if next_etapa == -1:
            next_etapa = text.find('## ', etapa_start + 1)
        if next_etapa == -1:
            next_etapa = len(text)
        
        etapa_content = text[etapa_start:next_etapa]
        
        # Extraer los pasos dentro de la etapa
        step_pattern = r'\d+\.\s+(.+?)(?=\n\d+\.|\n$)'
        step_matches = re.findall(step_pattern, etapa_content)
        
        if step_matches:
            # Hay pasos numerados
            for step_text in step_matches:
                steps.append({
                    'title': step_text.strip(),
                    'bullets': [],
                    'body': '',
                    'approval': is_approval
                })
        else:
            # No hay pasos numerados, extraer el contenido completo como un paso
            # Limpiar el contenido (eliminar el título de la etapa)
            content_lines = etapa_content.split('\n')
            content_text = '\n'.join(content_lines[1:])  # Eliminar la primera línea (título)
            content_text = content_text.strip()
            
            if content_text:
                steps.append({
                    'title': etapa_title.replace('🔒 ', '').strip(),
                    'bullets': [],
                    'body': content_text[:200],  # Limitar a 200 caracteres
                    'approval': is_approval
                })
    
    return steps

def parse_flujo_analista(skill_path):
    """Extrae los pasos del flujo-analista, incluyendo aprobaciones."""
    text = Path(skill_path).read_text(encoding='utf-8')
    steps = []
    
    # Extraer las fases
    fase_pattern = r'### Fase \d+ — (.+?)\n(.*?)(?=### Fase|##|$)'
    fase_matches = re.findall(fase_pattern, text, re.DOTALL)
    
    for fase_num, fase_content in fase_matches:
        # Extraer los pasos dentro de la fase
        step_pattern = r'\d+\.\s+(.+?)(?=\n\d+\.|\n$)'
        step_matches = re.findall(step_pattern, fase_content)
        
        for step_text in step_matches:
            # Detectar aprobaciones
            is_approval = 'aprueba' in step_text.lower() or 'aprobación' in step_text.lower()
            
            steps.append({
                'title': step_text.strip(),
                'bullets': [],
                'body': '',
                'approval': is_approval
            })
    
    return steps

def parse_qa_integral(skill_path):
    """Extrae los pasos del qa-integral: fases, decisiones (visto bueno/bloqueo) y features E2E."""
    text = Path(skill_path).read_text(encoding='utf-8')
    steps = []

    # Extraer las fases (### Fase N — Título) y su contenido
    fase_pattern = r'### Fase \d+ — (.+?)\n(.*?)(?=### Fase|## |\Z)'
    fase_matches = re.findall(fase_pattern, text, re.DOTALL)

    for fase_title, fase_content in fase_matches:
        current = None
        for line in fase_content.splitlines():
            stripped = line.strip()
            m = re.match(r'^\d+\.\s+(.+)$', stripped)
            if m:
                if current:
                    steps.append(current)
                current = {
                    'title': m.group(1).strip(),
                    'bullets': [],
                    'body': '',
                    'approval': False,
                    'feature': False,
                }
            elif stripped.startswith('- ') and current is not None:
                current['bullets'].append(stripped[2:].strip())
        if current:
            steps.append(current)

    # Detectar decisiones (visto bueno/bloqueo/aprobación) y features E2E
    for step in steps:
        texto = (step['title'] + ' ' + ' '.join(step['bullets'])).lower()
        step['approval'] = any(
            k in texto for k in ('aprueba', 'aprobación', 'visto bueno', 'bloqueo', 'bloquea')
        )
        step['feature'] = 'feature' in texto or 'spec' in texto

    return steps

def generate_drawio_xml(steps, diagram_name):
    """Genera el XML drawio para los pasos (swimlane flowchart style con decisiones y ciclos)."""
    cells = ['<mxCell id="0" />', '<mxCell id="1" parent="0" />']

    num_steps = len(steps)
    page_width = max(num_steps * 420 + 200, 1200)

    # Detectar decisiones y ciclos
    decisions, cycles = parse_decisions_and_cycles(steps)

    # Crear swimlanes para humanos e IA
    swimlane_id_human = "swimlane-human"
    swimlane_id_ia = "swimlane-ia"
    
    cells.append(
        f'<mxCell id="{swimlane_id_human}" parent="1" style="{SWIMLANE_HUMAN}" '
        f'value="HUMANO" vertex="1">'
    )
    cells.append(f'<mxGeometry height="600" width="{page_width}" x="0" y="0" as="geometry" />')
    cells.append('</mxCell>')
    
    cells.append(
        f'<mxCell id="{swimlane_id_ia}" parent="1" style="{SWIMLANE_IA}" '
        f'value="IA · Agentes" vertex="1">'
    )
    cells.append(f'<mxGeometry height="600" width="{page_width}" x="0" y="600" as="geometry" />')
    cells.append('</mxCell>')

    for i, step in enumerate(steps):
        node_id = f"node-{i}"
        x = 100 + i * 420
        
        # Determinar el swimlane padre basado en el índice del paso
        # Paso par -> HUMANO swimlane, paso impar -> IA swimlane
        if i % 2 == 0:
            parent_swimlane = swimlane_id_human
            y = 100  # Y relativo al swimlane HUMANO
        else:
            parent_swimlane = swimlane_id_ia
            y = 100  # Y relativo al swimlane IA

        # Value: título bold + bullets
        # Para nodos de decisión, no usar estilos inline (usar el estilo del nodo)
        is_decision = any(d['step'] == i for d in decisions)
        
        if is_decision:
            # Para decisiones, usar texto simple sin font inline
            value = html.escape(step["title"])
            if step['bullets']:
                value += '<br/>' + '<br/>'.join(html.escape(b) for b in step['bullets'])
            if step['body']:
                value += '<br/>' + html.escape(step['body'])
            style = DECISION
        else:
            # Para otros nodos, usar estilos inline
            value = f'<font style="font-size: 20px;"><b>{html.escape(step["title"])}</b></font>'
            if step['bullets']:
                value += '<div>' + '<br/>'.join(html.escape(b) for b in step['bullets']) + '</div>'
            if step['body']:
                value += f'<div>{html.escape(step["body"])}</div>'
            
            # Determinar el estilo basado en el tipo de paso
            if i % 2 == 0:  # Humano
                style = NODE_HUMAN
            else:  # IA
                style = NODE_IA

        cells.append(
            f'<mxCell id="{node_id}" parent="{parent_swimlane}" style="{style}" '
            f'value="{html.escape(value)}" vertex="1">'
        )
        # Para nodos de decisión, usar geometría más grande
        if is_decision:
            cells.append(f'<mxGeometry height="240" width="480" x="{x}" y="{y}" as="geometry" />')
        else:
            cells.append(f'<mxGeometry height="180" width="320" x="{x}" y="{y}" as="geometry" />')
        cells.append('</mxCell>')

        # Edge al siguiente nodo
        if i < num_steps - 1:
            edge_id = f"edge-{i}"
            
            # Si hay un ciclo en este paso, usar estilo de ciclo
            is_cycle = any(c['step'] == i for c in cycles)
            if is_cycle:
                edge_style = CYCLE_EDGE
            else:
                edge_style = CYCLE_EDGE  # Por ahora todos son ciclos discontinuos
                
            cells.append(
                f'<mxCell id="{edge_id}" parent="1" source="{node_id}" '
                f'target="node-{i+1}" style="{edge_style}" edge="1">'
            )
            cells.append('<mxGeometry relative="1" as="geometry" />')
            cells.append('</mxCell>')

    # Agregar etiquetas de ciclo si las hay
    for cycle in cycles:
        cycle_id = f"cycle-{cycle['step']}"
        cycle_label = f'<font style="font-size: 16px;"><b>{html.escape(cycle["label"])}</b></font>'
        
        cells.append(
            f'<mxCell id="{cycle_id}" parent="1" style="{OUTPUT_NODE}" '
            f'value="{html.escape(cycle_label)}" vertex="1">'
        )
        cells.append(f'<mxGeometry height="80" width="200" x="{100 + cycle["step"] * 420}" y="500" as="geometry" />')
        cells.append('</mxCell>')

    # Agregar leyenda al final del diagrama
    legend_y = 1300  # Posición Y para la leyenda
    legend_x = 100   # Posición X para la leyenda
    
    # Leyenda: Interactúa el HUMANO (QA) - ámbar/amarillo
    cells.append(
        f'<mxCell id="legend-human-qa" parent="1" style="{LEGEND_HUMAN_QA}" '
        f'value="Interactúa el HUMANO (QA)" vertex="1">'
    )
    cells.append(f'<mxGeometry height="60" width="300" x="{legend_x}" y="{legend_y}" as="geometry" />')
    cells.append('</mxCell>')
    
    # Leyenda: Interactúa el HUMANO (Desarrollo) - ámbar/amarillo
    cells.append(
        f'<mxCell id="legend-human-dev" parent="1" style="{LEGEND_HUMAN_DEV}" '
        f'value="Interactúa el HUMANO (Desarrollo)" vertex="1">'
    )
    cells.append(f'<mxGeometry height="60" width="300" x="{legend_x + 220}" y="{legend_y}" as="geometry" />')
    cells.append('</mxCell>')
    
    # Leyenda: Interactúa el IA (agentes) - turquesa
    cells.append(
        f'<mxCell id="legend-ia" parent="1" style="{LEGEND_IA}" '
        f'value="Interactúa el IA (agentes)" vertex="1">'
    )
    cells.append(f'<mxGeometry height="60" width="300" x="{legend_x + 440}" y="{legend_y}" as="geometry" />')
    cells.append('</mxCell>')
    
    # Leyenda: Decisión / aprobación humana - rosa/rojo (rombo)
    cells.append(
        f'<mxCell id="legend-decision" parent="1" style="{LEGEND_DECISION}" '
        f'value="Decisión / aprobación humana" vertex="1">'
    )
    cells.append(f'<mxGeometry height="60" width="300" x="{legend_x + 660}" y="{legend_y}" as="geometry" />')
    cells.append('</mxCell>')
    
    # Leyenda: Ciclo Humano ↔ IA - verde (ciclos)
    cells.append(
        f'<mxCell id="legend-cycle" parent="1" style="{LEGEND_CYCLE}" '
        f'value="Ciclo Humano ↔ IA" vertex="1">'
    )
    cells.append(f'<mxGeometry height="60" width="300" x="{legend_x + 880}" y="{legend_y}" as="geometry" />')
    cells.append('</mxCell>')
    
    # Leyenda: Salida del ciclo / entrega - turquesa
    cells.append(
        f'<mxCell id="legend-output" parent="1" style="{LEGEND_OUTPUT}" '
        f'value="Salida del ciclo / entrega" vertex="1">'
    )
    cells.append(f'<mxGeometry height="60" width="300" x="{legend_x + 1100}" y="{legend_y}" as="geometry" />')
    cells.append('</mxCell>')

    xml = f'''<mxfile host="Electron">
  <diagram name="{diagram_name}" id="diagram-{diagram_name}">
    <mxGraphModel dx="1000" dy="600" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{page_width}" pageHeight="1500" math="0" shadow="0">
      <root>
        {''.join(cells)}
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>'''
    return xml

def generate_html(xml, diagram_name):
    """Genera el HTML embed con data-mxgraph (mismo formato que la referencia)."""
    cfg = {
        'highlight': '#0000ff',
        'nav': True,
        'resize': True,
        'dark-mode': 'auto',
        'toolbar': 'zoom layers tags lightbox',
        'edit': '_blank',
        'xml': xml,
    }
    cfg_json = html.escape(json.dumps(cfg, ensure_ascii=False))

    html_content = f'''<!--[if IE]><meta http-equiv="X-UA-Compatible" content="IE=5,IE=9" ><![endif]-->
<!DOCTYPE html>
<html>
<head>
<title>{diagram_name}</title>
<meta charset="utf-8"/>
</head>
<body><div class="mxgraph" style="max-width:100%;border:1px solid transparent;" data-mxgraph="{cfg_json}"></div>
<script type="text/javascript" src="https://viewer.diagrams.net/js/viewer-static.min.js"></script>
</body>
</html>'''
    return html_content


def main():
    manager_skill = os.path.join(AGENTES, 'sinergia-manager', 'SKILL.md')
    flujo_skill = os.path.join(AGENTES, 'sinergia-flujo', 'SKILL.md')

    if not os.path.exists(manager_skill):
        print(f"✗ No se encontró {manager_skill}", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(flujo_skill):
        print(f"✗ No se encontró {flujo_skill}", file=sys.stderr)
        sys.exit(1)

    manager_steps = parse_manager(manager_skill)
    flujo_steps = parse_flujo(flujo_skill)

    print(f"Manager: {len(manager_steps)} pasos")
    print(f"Flujo: {len(flujo_steps)} pasos")


    # Flujo-analista
    flujo_analista_skill = os.path.join(AGENTES, 'sinergia-flujo-analista', 'SKILL.md')
    if os.path.exists(flujo_analista_skill):
        flujo_analista_steps = parse_flujo_analista(flujo_analista_skill)
        print(f"Flujo-analista: {len(flujo_analista_steps)} pasos")
    else:
        print(f"✗ No se encontró {flujo_analista_skill}", file=sys.stderr)
        sys.exit(1)

    # QA-integral
    qa_integral_skill = os.path.join(AGENTES, 'sinergia-qa-integral', 'SKILL.md')
    if os.path.exists(qa_integral_skill):
        qa_integral_steps = parse_qa_integral(qa_integral_skill)
        print(f"QA-integral: {len(qa_integral_steps)} pasos")
    else:
        print(f"✗ No se encontró {qa_integral_skill}", file=sys.stderr)
        sys.exit(1)

    outputs = []
    for name, steps in [
        ('Diagrama_Manager', manager_steps),
        ('Diagrama_Flujo_HU', flujo_steps),
        ('Diagrama_Flujo_Analista', flujo_analista_steps),
        ('Diagrama_QA_Integral', qa_integral_steps)
    ]:
        xml = generate_drawio_xml(steps, name)
        html_content = generate_html(xml, name)
        output_path = os.path.join(DIAGRAMAS, f'{name}.drawio.html')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        outputs.append(output_path)
        print(f"✓ Generado {output_path} ({len(html_content)} bytes)")

    return 0


if __name__ == '__main__':
    sys.exit(main())