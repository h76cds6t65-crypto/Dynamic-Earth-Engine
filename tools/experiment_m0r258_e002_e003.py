import json,tempfile
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as n, natural, spatial, coast_owners, core_recovery_audit as audit
from src.m0 import digest, Rejected
from src.e002_e003_spill_index import compile_index
LEVELS=(-1000,-999,0,999,1000,1999,2000,2001,0)

def reference(e, rows, cols, level, seeds):
    # independent integer-coordinate repeated closure, no native adjacency
    wet={(r,c) for r in range(rows) for c in range(cols) if e[f'r{r}c{c}']<=level}
    found=wet & seeds
    while True:
        new=found | {q for q in wet if any((q[0]+a,q[1]+b) in found for a,b in ((1,0),(-1,0),(0,1),(0,-1)))}
        if new==found:return {f'r{r}c{c}' for r,c in found}
        found=new

def boundary(rows,cols):return {(r,c) for r in range(rows) for c in range(cols) if r in (0,rows-1) or c in (0,cols-1)}

def synthetic():
    e=natural.fixture()['elevation'];g=spatial.geometry(5,5,1000);seeds={(0,0),(0,1),(1,0)}
    result=[]
    for opened in (False,True):
        x=e.copy()
        if opened:x.update(r1c1=0,r1c2=0)
        # r1c2 adjacent r2c2 basin, no other boundary below 0
        a=set(spatial.ocean_mask(x,0,g));b=reference(x,5,5,0,seeds)
        assert a==b and ('r2c2' in a)==opened
        assert set(compile_index(x,g).mask(0))==a
        result.append(dict(opened=opened,mask=sorted(a)))
    return result

def reject(w,fn):
    before=audit.snapshot(w)
    try:fn()
    except Rejected:pass
    else:raise AssertionError('expected rejection')
    assert audit.snapshot(w)==before

def run(root):
    sy=synthetic(); worlds=[]
    for j in range(2):
        p=root/f'w{j}.db';w=n.World(p,profile='natural');rows=[];checks=0;rejections=0
        try:
            first=w.verify()['natural'];e=first['elevation_mm'];bed=first['bed_solid_ng'];f=first['config'];nr,nc=f['rows'],f['cols'];g=spatial.geometry(nr,nc,f['side_mm']);bd=boundary(nr,nc);seeds={q for q in bd if e[f'r{q[0]}c{q[1]}']<=-1000};basin={f'r{r}c{c}' for r in (4,5) for c in (4,5)};prev=set(first['sea']);idx=compile_index(e,g)
            for i,l in enumerate(LEVELS):
                cmd=n.command(f'sea{i}',i,'sea_level',profile='natural',level_mm=l);r=w.execute('coordinator',cmd,1);assert w.execute('coordinator',cmd,1)==r
                s=w.verify()['natural'];mask=set(s['sea']);eff=r['effects'][0]
                assert mask==reference(e,nr,nc,l,bd);checks+=1
                assert mask==reference(e,nr,nc,l,seeds);checks+=1
                assert mask==set(idx.mask(l));checks+=1
                assert (basin<=mask if l>=2000 else not basin&mask);checks+=1
                if 0<i<8:assert prev<=mask;checks+=1
                assert set(eff['inundated'])==mask-prev;checks+=1
                assert set(eff['disconnected'])==prev-mask;checks+=1
                assert s['elevation_mm']==e and s['bed_solid_ng']==bed;checks+=1
                assert sum(s['water_ng'].values())==s['initial_ng']+s['rain_in_ng']+s['sea_in_ng']-s['sea_out_ng']-s['irrigation_out_ng'];checks+=1
                assert sum(s['bed_solid_ng'].values())+sum(s['suspended_ng'].values())+s['sediment_out_ng']==s['initial_solid_ng'];checks+=1
                assert all(s['water_ng'][k]==(l-e[k])*g[-2] for k in mask);checks+=1
                rows.append(dict(level_mm=l,cells=len(mask),area_mm2=len(mask)*f['area_mm2'],basin_marine=basin<=mask,receipt=digest(r),state=digest(s)));prev=mask
            for value in (True,5001,-2001):
                reject(w,lambda:w.execute('coordinator',n.command('bad',len(LEVELS),'sea_level',profile='natural',level_mm=value),1));rejections+=1
            real=coast_owners._map_stage
            with patch.object(coast_owners,'_map_stage',side_effect=lambda s,l,g: [] if l==2002 else real(s,l,g)):
                reject(w,lambda:w.execute('coordinator',n.command('wrongmap',len(LEVELS),'sea_level',profile='natural',level_mm=2002),1));rejections+=1
            w.checkpoint();before=audit.snapshot(w);w.close();w=n.World(p,profile='natural');assert audit.snapshot(w)==before
            cp=root/f'copy{j}.db';assert n.recover_copy(p,cp,profile='natural')==before['state'];other=n.World(cp,profile='natural')
            try:assert audit.snapshot(other)==before
            finally:other.close()
            worlds.append(dict(rows=rows,checks=checks,rejections=rejections,head=digest(before)))
        finally:w.close()
    assert worlds[0]==worlds[1]
    return dict(worlds=2,commits=2*len(LEVELS),retries=2*len(LEVELS),checks=sum(x['checks'] for x in worlds),rejections=sum(x['rejections'] for x in worlds),synthetic=sy,reopens=2,recovery_copies=2,results=worlds)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:print(json.dumps(run(Path(td)),sort_keys=True,indent=2))
