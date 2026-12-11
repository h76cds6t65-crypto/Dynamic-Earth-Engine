"""Static contact sheet of verified frames, not interpolated physics or real geography."""
import json,sys
from pathlib import Path
from html import escape
from src.micro_world_map import color,LAYERS

def render(result):
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1540" viewBox="0 0 1120 1540">','<rect width="1120" height="1540" fill="#f7f9fa"/>','<g font-family="sans-serif" fill="#243447">','<text x="24" y="32" font-size="24" font-weight="bold">M0R114 | Two independent synthetic worlds</text>','<text x="24" y="54" font-size="13">5 m x 5 m each · 100 cells · committed versions only · no time interpolation or hazard damage</text>']
    for stream,top in [('natural',90),('civil',818)]:
        a.append(f'<text x="24" y="{top}" font-size="20" font-weight="bold">{stream.title()} history</text>')
        fs=result['streams'][stream]['frames']
        for idx,f in enumerate(fs):
            x=24+(idx%5)*219;y=top+39+(idx//5)*203;m=f['map'];c=f['civil']; name=c.get('event_name','');
            if stream=='natural':name=f['transition']['command'] if f['transition'] else 'genesis'
            a.append(f'<text x="{x}" y="{y-8}" font-size="12">v{m["version"]} · {int(m["tick_ns"])/1e9:g}s · {escape(name)}</text>')
            villages={v['cell']:k for k,v in c['villages'].items()}
            for k,r in f['cells'].items():
                row,col=map(int,k[1:].split('c'));xx=x+col*15;yy=y+row*15;n=r['natural'];p=r['registry']
                fill=color(n,LAYERS[2]) if stream=='natural' else {'farm':'#7ca66a','house':'#b88d63','road':'#777777','vacant':'#d6c8a4','unregistered':'#e2e3df'}[p['registered_use']]
                a.append(f'<rect x="{xx}" y="{yy}" width="15" height="15" fill="{fill}" stroke="#fff" stroke-width=".4"/>')
                if n['ocean']:a.append(f'<rect x="{xx}" y="{yy}" width="15" height="15" fill="#245b89" opacity=".55"/>')
                if stream=='civil' and p['road_built']:a.append(f'<rect x="{xx+5}" y="{yy+5}" width="5" height="5" fill="#303030"/>')
                if stream=='civil' and k in villages:a.append(f'<circle cx="{xx+7.5}" cy="{yy+7.5}" r="5" fill="#fff" stroke="#333"/><text x="{xx+7.5}" y="{yy+10}" text-anchor="middle" font-size="8">{escape(villages[k])}</text>')
            line=f'Sea level {m["sea_level_mm"]} mm' if stream=='natural' else f'Corridor {c["corridor_available"]} | road cells {len(c["road_cells"])}'
            a.append(f'<text x="{x}" y="{y+165}" font-size="11">{line}</text>')
    a.append('<text x="24" y="747" font-size="12">Natural: fixed water depth bins (mm), ocean overlay blue</text>')
    for j,(fill,lab) in enumerate(zip(LAYERS[2][3],['0','(0,1]','(1,10]','(10,100]','(100,1000]','&gt;1000'])):
        x=24+145*j;a.append(f'<rect x="{x}" y="760" width="14" height="14" fill="{fill}"/><text x="{x+20}" y="772" font-size="12">{lab}</text>')
    a.append('<text x="24" y="1470" font-size="12">Civil: green farm · brown house · grey road · tan vacant · light grey unregistered · blue ocean · dark square road · circle village</text>')
    a.append('<text x="24" y="1495" font-size="12">Land registration persists under ocean overlay. M1 convergence FAIL; no actual damage, sovereignty, or field validation.</text></g></svg>')
    return '\n'.join(a)+'\n'
if __name__=='__main__':Path(sys.argv[2]).write_text(render(json.loads(Path(sys.argv[1]).read_text())))
