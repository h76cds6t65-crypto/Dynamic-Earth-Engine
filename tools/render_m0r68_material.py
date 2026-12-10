"""Render actual GEO03 mask output; flat diagnostics, not physical textures."""
import json
from pathlib import Path
from html import escape
ROOT=Path('evidence/M0R68-materials')
WET={'unknown':'#999999','dry':'#c9b89b','wet':'#83b4cf','ocean':'#315d91'}
USE={None:'#999999','unregistered':'#d6d6d6','vacant':'#e5ceae','farm':'#c6a44b','house':'#8a6251','road':'#626b73'}
def render():
    panels=[('cover_initial','cover','Cover before'),('cover_final','cover','Cover after'),('natural_initial','wet','Wet status before'),('natural_final','wet','Wet status after'),('civil','use','Civil land use'),('landscape_unknown','cover','Unknown cover: 8 x 8 km')]
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="700" viewBox="0 0 980 700">','<rect width="980" height="700" fill="#f8fafb"/>','<g font-family="sans-serif" fill="#243447">','<text x="24" y="30" font-size="21" font-weight="bold">GEO03 | synthetic material masks, read-only</text>']
    for i,(case,layer,label) in enumerate(panels):
        v=json.loads((ROOT/case/'view.json').read_text()); nr=v['geometry']['rows'];nc=v['geometry']['cols'];side=210/max(nr,nc);x=24+(i%3)*320;y=75+(i//3)*290
        s.append(f'<text x="{x}" y="{y-10}" font-size="15" font-weight="bold">{escape(label)}</text>')
        for k,cell in v['cells'].items():
            r,c=map(int,k[1:].split('c'));color=('#'+''.join(f'{v:02x}' for v in cell['diagnostic_rgb'])) if layer=='cover' else WET[cell['wet_status'] or 'unknown'] if layer=='wet' else USE[cell['land_use']];s.append(f'<rect x="{x+c*side:.6f}" y="{y+r*side:.6f}" width="{side:.6f}" height="{side:.6f}" fill="{color}" stroke="#ffffff" stroke-width="{0.7 if nr<=10 else 0}"/>')
        s.append(f'<text x="{x}" y="{y+232}" font-size="12">{nr} x {nc} cells | {len(v["geometry"]["faces"])} triangles</text>')
    s+=['<text x="24" y="651" font-size="12">Cover: green forest, ochre crop, brown fallow, gray unknown; mixed colors are fractions, not parcels.</text>','<text x="24" y="669" font-size="12">Water status: beige dry, light blue wet, dark blue ocean. Use: gray unregistered, gold farm, brown house, tan vacant.</text>','<text x="24" y="687" font-size="12">No real geography, water surface, PBR calibration, or runtime activation.</text>','</g></svg>'];return '\n'.join(s)+'\n'
if __name__=='__main__':Path('evidence/M0R68-material-preview.svg').write_text(render())
