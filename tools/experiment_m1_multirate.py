"""E018 two-rate real regional transport in the existing persisted main loop."""
import json,os,tempfile
from pathlib import Path
from fractions import Fraction as F
from src.m1_world_runtime import manifest,open_world,run,cursor
from src.r02_epoch_ledger import token
from src.r02_epoch_morph import state_for,unpack
from src.r02_amr_policy import initial as amr_initial,policy
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_epoch_physics import fraction
from src.e018_subcycle import extensive,subcycle_bed
from src.r02_nonflat_feedback import bed_geometry
from src.r02_stitched_morph import advance
from src.r02_joint_checkpoint import wire
from tools.experiment_r02_epoch_morph import fixtures,DT,reject
from tools.experiment_r02_epoch_workers import pools
from tools.experiment_r02_carbon_carriers import tags


def science():
    counts=dict(cases=0,advances=0,remaps=0,water_faces=0,solid_faces=0,mixed_faces=0,carbon_faces=0,
                frozen=0,serial_matches=0,reopens=0,guards=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp,pools() as workers:
        fs=list(fixtures())
        for index in (0,2):
            pair,m,_,b,p,d=fs[index]
            u=tuple((.25 if k.startswith('A:') else .20,.04,0.) for k in m.keys)
            x=extensive(m,u,tuple(F(v[0])*F(a)*2 for v,a in zip(u,m.areas)))
            z=tuple(v[0] for v in bed_geometry(m,b,d))
            a,audit,pids=advance(pair,m,x,b,p,d,F(DT,2*10**9),workers=workers,ratio=2)
            serial=subcycle_bed(m,x,F(DT,2*10**9),2,z,ratio=2)
            assert a[3]==serial[1] and len(pids)==2 and os.getpid() not in pids
            counts['serial_matches']+=1
            assert a[3]!=subcycle_bed(m,x,F(DT,2*10**9),2,z,ratio=1)[1]
            for i,k in enumerate(m.keys):
                if '/t' not in k and a[3][0][3][i]!=a[3][1][3][i]:counts['frozen']+=1
            dry=list(x);dry[0]=(F(0),)*4
            counts['guards']+=reject(lambda:advance(pair,m,tuple(dry),b,p,d,F(DT,2*10**9),workers=workers,ratio=2),'fully wet')
            phys=state_for(pair,0,0,x,b,p,d)
            cfg=policy(pair,low=F(0),high=F(1,1000),budget=F(100),max_cells=len(m.keys)+14,min_fine=1,cooldown_ns=DT)
            closed=carbon_initial(amr_initial(phys,cfg),tags(x,b,p),mode='amr')
            plan=manifest(1,closed,DT,2*DT,regional_ratio=2)
            path=Path(tmp)/f'{index}.db';l=open_world(path,plan)
            start=cursor(plan,token(l.genesis()));first=run(l,plan,start,workers,max_events=1)
            assert first['status']=='EVENT_BUDGET';l.close();l=open_world(path,plan)
            counts['reopens']+=1;end=run(l,plan,first['cursor'],workers,max_events=8)
            assert end['status']=='COMPLETE' and end['tick_ns']==2*DT
            old=l.genesis()
            for (raw,) in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
                ev=json.loads(raw)
                if ev['kind']=='advance':
                    counts['advances']+=1
                    _,mesh,*_=unpack(old['state']['closed']['base']['physical'])
                    rr=ev['receipt']['closed'];log=rr['base']['physical'][3]
                    for step in log:
                        for i,j,left,right in step[2]:
                            if j is None or mesh.keys[i].split(':')[0]==mesh.keys[j].split(':')[0]:continue
                            assert left[0]==right[0] and left[3]==right[3]
                            w,solid=fraction(left[0]),fraction(left[3])
                            counts['water_faces']+=bool(w);counts['solid_faces']+=bool(solid)
                            counts['mixed_faces']+=bool(w) and (('/t' in mesh.keys[i])!=('/t' in mesh.keys[j]))
                    counts['serial_matches']+=1
                else:counts['remaps']+=1
                old=ev
            assert end['cursor']['head']==list(token(l.verify(tuple(end['cursor']['head']))))
            heads.append(end['cursor']['head']);l.close();counts['cases']+=1
    assert counts['water_faces'] and counts['solid_faces'] and counts['mixed_faces'] and counts['remaps'] and counts['frozen']
    counts.pop('carbon_faces')
    return dict(counts=counts,heads=heads,scope='actual two-rate fully wet regional seam transport, persisted AMR/carbon; coast remains disjoint')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
