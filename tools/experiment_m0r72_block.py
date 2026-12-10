import json,sys,time,statistics,math
from pathlib import Path
from fractions import Fraction as F
from src.m0 import digest
from src.terrain_mesh_candidate import mesh,obj
from src.terrain_block_lod_candidate import prepare,select,emit
from src.terrain_lod_candidate import plan,select as lossless_select,emit as lossless_emit
from tools.experiment_m0r71_lod import fixtures
from tools.experiment_m0r64_geo01 import landscape

def evidence(m,unknown=False):
    return dict(source=digest(m),cells={} if unknown else {o:dict(dry=True,protected=False,material='synthetic') for o in m['owners']})

def cases():
    s=250000;n=8
    yield 'affine',mesh([[100*r+200*c for c in range(n)] for r in range(n)],s),False
    yield 'checker',mesh([[1000*((r+c)%2) for c in range(n)] for r in range(n)],s),False
    yield 'sinusoid',mesh([[round(5000*math.sin(r*.8)*math.cos(c*.7)) for c in range(n)] for r in range(n)],s),False
    yield 'ridge',mesh([[200000 if c==3 else 0 for c in range(n)] for r in range(n)],s),False
    yield 'rugged',mesh([row[:n] for row in landscape()[:n]],s),False
    _,m=fixtures()[-1];yield 'historical_unknown',m,True

def run():
    rows=[]
    for name,m,unknown in cases():
        e=evidence(m,unknown);h=digest(m);side=m['side_mm'];p=prepare(m,e);l=plan(m);fine=len(m['faces']);old=lossless_emit(m,l,lossless_select(l,(0,0,100*side),4*side,3*side));views=[]
        for label,scale,approx in [('near',max(1,side//200),True),('strict_far',side//2,False),('approx_far',side//2,True),('approx_mid',side//50,True),('near_return',max(1,side//200),True)]:
            a=emit(m,p,select(p,scale,approximate=approx));assert digest(m)==h
            out=Path(f'evidence/M0R72-{name}-{label}.json');out.write_text(json.dumps(a,sort_keys=True,separators=(',',':'))+'\n');meshout=obj(a);Path(f'evidence/M0R72-{name}-{label}.obj').write_text(meshout)
            v=dict(label=label,scale_mm_px=scale,faces=len(a['faces']),vertices=len(a['vertices']),coarse_blocks=a['coarse_blocks'],owner_nonzero=len(a['owner_integral_residual_mm3']),max_error_mm=float(F(*map(int,a['max_error_mm']))),max_owner_mean_error_mm=float(F(*map(int,a['max_owner_mean_error_mm']))),boundary_edges=a['boundary_edges'],obj_bytes=len(meshout.encode()));v['pixel_upper_bound']=v['max_error_mm']/scale;views.append(v)
        assert views[0]['faces']==views[-1]['faces']==fine
        rows.append(dict(name=name,fine=fine,old_lossless=len(old['faces']),source=h,protected_blocks=sum(b['reason'] is not None for b in p['blocks']),views=views))
    return dict(screen='PASS_BOUNDED_DIAGNOSTIC_NOT_ACTIVATED',cases=rows,authority_changed=False,formal_performance='NOT_RUN')

def cost():
    rows=[]
    for name,m,unknown in list(cases())[:2]:
        e=evidence(m,unknown);side=m['side_mm'];p=prepare(m,e);s=select(p,side//2,approximate=True);a=emit(m,p,s);samples={k:[] for k in ['prepare','select','emit','obj_fine','obj_candidate']}
        for _ in range(5):
            for key,fn in [('prepare',lambda:prepare(m,e)),('select',lambda:select(p,side//2,approximate=True)),('emit',lambda:emit(m,p,s)),('obj_fine',lambda:obj(m)),('obj_candidate',lambda:obj(a))]:
                t=time.perf_counter_ns();fn();samples[key].append(time.perf_counter_ns()-t)
        rows.append(dict(name=name,samples_ns=samples,median_ns={k:statistics.median(v) for k,v in samples.items()}))
    return dict(scope='local warm CPU diagnostic; 5 samples; no FPS or formal performance',cases=rows)
if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else run(),sort_keys=True,separators=(',',':')))
