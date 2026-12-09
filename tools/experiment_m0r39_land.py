"""Prescribed synthetic land conversion; no runtime, no water model."""
from dataclasses import asdict
import json
from src.land_cover_candidate import Cell,World,totals,convert


def fixture():
    return World(tuple(Cell(f'r{r}c{c}',10000,10000 if r else 0,0 if r else 10000,0,100000000 if r else 0) for r in range(4) for c in range(4)),work_left=52500)


def run():
    w=fixture(); initial=totals(w); frames=[{'state':asdict(w),'totals':initial}]
    for cmd in [('r1c0','clear',5000),('r1c1','clear',10000),('r2c1','clear',7500),('r0c0','abandon',2500),('r1c0','clear',2500)]:
        w,r=convert(w,*cmd); t=totals(w)
        assert t['area_m2']==initial['area_m2'] and t['dry_total_g']==initial['dry_total_g']
        frames.append({'state':asdict(w),'totals':t,'receipt':r})
    expected={'area_m2':160000,'forest_m2':95000,'crop_m2':62500,'fallow_m2':2500,'standing_g':950000000,'wood_g':150000000,'slash_g':100000000,'dry_total_g':1200000000}
    assert totals(w)==expected and w.work_left==0
    try: convert(w,'r3c0','clear',1)
    except ValueError as e: rejection=str(e)
    else: raise AssertionError('expected rejection')
    return {'scope':'synthetic prescribed requests; decision rounds not years','frames':frames,'final_expected':expected,'rejection':rejection,'area_residual_m2':0,'dry_mass_residual_g':0}


def svg(result):
    # Each box is a horizontal proportion bar, not a spatial reconstruction.
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="730" height="390" viewBox="0 0 730 390">','<rect width="730" height="390" fill="#fff"/>','<g font-family="sans-serif" fill="#20322b">','<text x="20" y="25" font-size="18">Synthetic land cover: cell fractions, not parcel shapes</text>']
    for panel,frame in enumerate((result['frames'][0],result['frames'][-1])):
        ox=25+panel*360
        s.append(f'<text x="{ox}" y="55" font-size="14">{"Initial" if panel==0 else "After five requests"}</text>')
        for i,c in enumerate(frame['state']['cells']):
            x=ox+(i%4)*78;y=70+(i//4)*66; offset=0
            for key,color in [('forest_m2','#48754d'),('crop_m2','#cfad59'),('fallow_m2','#ae8f78')]:
                width=70*c[key]/c['area_m2'];s.append(f'<rect x="{x+offset}" y="{y}" width="{width}" height="42" fill="{color}"/>');offset+=width
            s.append(f'<rect x="{x}" y="{y}" width="70" height="42" fill="none" stroke="#35483b"/><text x="{x}" y="{y+55}" font-size="10">{c["id"]}</text>')
    s.append('<text x="25" y="359" font-size="13">Green: forest | ochre: crop | brown: fallow</text><text x="25" y="380" font-size="12">Each cell 1 ha. No observed geography, no water solve.</text></g></svg>')
    return '\n'.join(s)+'\n'

if __name__=='__main__':
    from pathlib import Path
    r=run(); assert r==run(); Path('evidence/M0R39-land.svg').write_text(svg(r));print(json.dumps(r,indent=2))
