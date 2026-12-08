"""Render read-only map panels from a verified M1e experiment snapshot."""
import json,sys,html
from pathlib import Path
from src import adaptive

def render(data):
    start=data['committed']['initial'];end=data['committed']['final']; adaptive.verify(start,0);adaptive.verify(end,5*adaptive.NS)
    p=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="560" viewBox="0 0 1000 560">','<rect width="1000" height="560" fill="#f5f5ef"/>','<g font-family="sans-serif" fill="#263a3b">','<text x="35" y="42" font-size="25" font-weight="bold">Dynamic Earth Engine | M1e synthetic terrain</text>','<text x="35" y="67" font-size="13">Verified committed states • imposed sea head 0 mm • 5 seconds • 1 m² cells</text>']
    for offset,s,title in [(35,start,'Initial state'),(365,end,'Final state'),(695,end,'Bed elevation change (mm)')]:
        p.append(f'<text x="{offset}" y="105" font-size="16" font-weight="bold">{title}</text>')
        for k in sorted(s['elevation_mm']):
            r,c=int(k[1]),int(k[3]);x=offset+c*55;y=122+r*55;z=s['elevation_mm'][k];w=s['water_ng'][k]/1e12;dz=z-start['elevation_mm'][k]
            if offset==695:
                if dz<0:fill='#bf775d'
                elif dz>0:fill='#82a87a'
                else:fill='#e1e4dc'
                label=f'{dz:+d}'
            else:
                if k in s['sea']:fill='#3d819c'
                elif w>100:fill='#92b8c6'
                elif w>0:fill='#c3d1b2'
                else:fill='#a3ae88'
                label=str(z)
            p.append(f'<rect x="{x}" y="{y}" width="53" height="53" rx="2" fill="{fill}"/><text x="{x+26.5}" y="{y+22}" text-anchor="middle" font-size="12" font-weight="bold">{label}</text>')
            if offset!=695:p.append(f'<text x="{x+26.5}" y="{y+39}" text-anchor="middle" font-size="10">{w:.1f} kg</text>')
    p+=['<text x="35" y="425" font-size="13">Left/middle: elevation (mm), stored water (kg). Blue = connected sea; light blue = land water &gt;100 kg.</text>','<text x="35" y="448" font-size="13">Right: orange = erosion, green = deposition, grey = unchanged quantized elevation.</text>',f'<text x="35" y="480" font-size="12">Checkpoint: {html.escape(data["committed"]["checkpoint"])}</text>','<text x="35" y="515" font-size="13">Synthetic forcing and transport law. Not a geographic reconstruction or validated erosion rate.</text>','</g></svg>']
    return '\n'.join(p)+'\n'
if __name__=='__main__':Path(sys.argv[2]).write_text(render(json.loads(Path(sys.argv[1]).read_text())))
