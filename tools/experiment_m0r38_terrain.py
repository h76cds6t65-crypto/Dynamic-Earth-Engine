"""Archived observations only: no new simulation/replay."""
import json
from pathlib import Path
from src import terrain_diagnostic as t,m0_v19 as rt
from src.m0 import digest

def render(a,b):
    pal=['#e5e5d3','#b6cf9b','#79a779','#b5a26a','#aa7056','#6a4444'];p=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="340" viewBox="0 0 760 340">','<rect width="760" height="340" fill="#f7f9fa"/>','<g font-family="sans-serif" fill="#243447">','<text x="16" y="23" font-size="16">Archived synthetic terrain | slope rise/run bins and display LOD</text>']
    for j,(v,mode) in enumerate(((a,'slope'),(b,'slope'),(b,'lod'))):
        x=16+j*250;y=65;p.append(f'<text x="{x}" y="45" font-size="12">v{v["version"]} | {mode} | {v["source_hash"][:12]}</text>')
        for i,c in enumerate(v['cells'] if mode=='slope' else v['blocks']):
            n=10 if mode=='slope' else 5;w=220//n;fill=pal[c['bin']] if mode=='slope' else pal[sum(int(c['mean_mm'][0])>cut*int(c['mean_mm'][1]) for cut in (-1,0,1000,3000,5000))];p.append(f'<rect x="{x+(i%n)*w}" y="{y+(i//n)*w}" width="{w}" height="{w}" fill="{fill}" stroke="#fff" stroke-width="0.4"/>')
    p.append('<text x="16" y="305" font-size="11">Slope bins: 0 / (0,.1] / (.1,.5] / (.5,1] / (1,2] / &gt;2 | LOD elevation bins: -1,0,1000,3000,5000 mm</text><text x="16" y="324" font-size="11">5 x 5 m synthetic grid; LOD is display only, not physical AMR. No new simulation.</text></g></svg>');return '\n'.join(p)+'\n'

def main():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text());idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index'];a,b=raw['base'],raw['raw'][-1]['snapshot'];h0,h1=idx[0]['state_hash'],idx[-1]['state_hash'];assert a==rt.genesis('natural');assert digest(a)==h0 and digest(b)==h1
    x=t.project(a,rt.identity('natural'),h0);y=t.project(b,rt.identity('natural'),h1,a,h0);assert digest(a)==h0 and digest(b)==h1;assert sum(x['bins'])==sum(y['bins'])==100;assert sum(y['change'][k] for k in ('positive','negative','unchanged'))==100
    svg=render(x,y);Path('evidence/M0R38-terrain.svg').write_text(svg);print(json.dumps(dict(initial=x,final=y,read_only=True,new_simulation=False,source='M0R30 archived snapshots checked against M0R37 index',scope='synthetic local-static equal-square grid; no real DEM or AMR'),indent=2,sort_keys=True))
if __name__=='__main__':main()
