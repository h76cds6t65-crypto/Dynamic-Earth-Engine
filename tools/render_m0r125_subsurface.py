"""Static evidence panels; not a 3D renderer or a physical update."""
from html import escape
from pathlib import Path
import random
from tools.experiment_m0r125_subsurface import historical,fixture
from src.subsurface_view_candidate import aggregate,FIELDS

LABELS={'water_ng':'Surface water (zero / present)','soil_dry_ng':'Soil dry mass','rock_dry_ng':'Rock dry mass','aquifer_water_ng':'Aquifer water mass'}
def render(panels):
    w,h=1000,52+len(panels)*225
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">','<defs><pattern id="unknown" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#e5e7eb"/><path d="M0 7L7 0" stroke="#8c939e" stroke-width="1"/></pattern><pattern id="partial" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#f7e1ad"/><path d="M0 7L7 0" stroke="#a46615" stroke-width="1"/></pattern></defs>',f'<rect width="{w}" height="{h}" fill="#fafafa"/>','<g font-family="sans-serif" fill="#243447"><text x="18" y="24" font-size="18" font-weight="bold">M0R125 | independent read-only layer diagnostics</text><text x="18" y="44" font-size="11">Gray hatch: unknown | gold hatch: partial | blue-green: known (zero included) | no inferred vertical geometry</text>']
    for i,(label,v) in enumerate(panels):
        y=55+225*i;g=v['binding']['grid'];s=min(144/g['rows'],144/g['cols']);wid=g['cols']*s;hei=g['rows']*s
        b=v['binding'];o.append(f'<text x="18" y="{y+14}" font-size="13" font-weight="bold">{escape(label)} | {escape(b["identity"]["world"])} | v{b["version"]} | {b["tick_ns"]} ns | factor {v["factor"]}</text>')
        for j,k in enumerate(LABELS):
            x=18+247*j;yy=y+46;known=0;area=0;band=None
            o.append(f'<text x="{x}" y="{yy-9}" font-size="12">{LABELS[k]}</text>')
            for block in v['blocks']:
                row,col=block['origin_rc'];nr,nc=block['shape_rc'];a=block['area_mm2'];area+=a
                if k=='water_ng':
                    amount=block['surface'][k];coverage=a;desc=f'{amount} ng over {a} mm2';fill='#e0f2fe' if amount==0 else '#38a3a5'
                else:
                    l=block['subsurface'][k];coverage=l['known_area_mm2'];band=l['band_mm'];fill='url(#unknown)' if coverage==0 else 'url(#partial)' if coverage<a else '#38a3a5';desc=f'known area {coverage}/{a} mm2; subtotal {l["known_subtotal"]}; total {l["total"]} ng; band {band}'
                known+=coverage
                o.append(f'<rect x="{x+col*s:.4f}" y="{yy+row*s:.4f}" width="{nc*s:.4f}" height="{nr*s:.4f}" fill="{fill}" stroke="#7b8794" stroke-width="0.5"><title>{escape(desc)}</title></rect>')
            o.append(f'<text x="{x}" y="{yy+hei+13:.4f}" font-size="10">Known area: {known}/{area} mm2</text>')
            o.append(f'<text x="{x}" y="{yy+hei+26:.4f}" font-size="10">{escape("Native surface stock" if k=="water_ng" else "Vertical support unknown" if band is None else f"Local datum: {band[0]} to {band[1]} mm")}</text>')
    o.append('</g></svg>');return '\n'.join(o)+'\n'

def example():
    _,f,p=next((a for a in historical() if a[0]=='natural' and a[1]['map']['version']==14));s,h,e,q=fixture(random.Random(125),5,7)
    return render([('Historical synthetic surface',aggregate(f,p,k)) for k in (1,5)]+[('Independent synthetic underground fixture',aggregate(s,h,k,e,q)) for k in (1,3)])
if __name__=='__main__':print(example(),end='')
