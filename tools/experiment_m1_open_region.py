"""Actual open mixed-grid coastal candidate in the existing M1 world ledger."""
from fractions import Fraction as F
import tempfile,json
from pathlib import Path
from src.r02_epoch_morph import state_for,unpack
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.r02_epoch_ledger import token
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_open_region import boundary
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import DT,reject


def science():
    counts=dict(advances=0,remaps=0,seam_water=0,seam_sediment=0,seam_carbon=0,exterior_water=0,exterior_sediment=0,exterior_carbon=0,reopens=0,guards=0)
    pair,m,x,b,p,d=next(iter(compatible()))
    # Give wet cells sediment and tag all four carriers. Exterior is B's
    # outer side, not a guessed outlet from the native coastal reference.
    x=tuple(v[:3]+(v[0]*F(2),) for v in x)
    phys=state_for(pair,0,0,x,b,p,d)
    closed=carbon_initial(amr_initial(phys,config(pair,m,max_cells=len(m.keys)+7,low=F(0),high=F(1,100),protected=('A:r0c0','B:r0c0'))),tags(x,b,p),mode='amr')
    cfg=dict(patch='B',stage=wire(F(1,2)),sediment=wire(F(3)),dissolved=wire(F(1,20)),solid_fraction=wire(F(1,10)))
    counts['guards']+=reject(lambda:manifest(1,closed,DT,2*DT,regional_open=cfg,regional_ratio=2))
    counts['guards']+=reject(lambda:manifest(1,closed,DT,2*DT,regional_open=dict(cfg,patch='missing')))
    plan=manifest(1,closed,DT,2*DT,regional_open=cfg)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'open.db';l=open_world(path,plan)
        start=cursor(plan,token(l.genesis()))
        first=run(l,plan,start,None,max_events=1)
        assert first['events']==dict(advance=1,remap=0)
        l.close();l=open_world(path,plan)
        final=run(l,plan,start,None,recover=True,max_events=8)
        assert final['status']=='COMPLETE' and final['tick_ns']==2*DT
        body=l.verify(tuple(final['cursor']['head']));counts['reopens']+=1
        for raw, in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);r=e['receipt']['closed']
            if e['kind']=='remap':counts['remaps']+=1;continue
            counts['advances']+=1
            n=tuple(map(fraction,r['open_net']))
            for k,i in [('exterior_water',0),('exterior_sediment',3),('exterior_carbon',4)]:counts[k]+=bool(n[i])
            for _,edge,u,v,a,z,t in r['seams']:
                assert u.split(':')[0]!=v.split(':')[0]
                assert a[0]==z[0] and a[3]==z[3]
                counts['seam_water']+=bool(fraction(a[0]))
                counts['seam_sediment']+=bool(fraction(a[3]))
                counts['seam_carbon']+=any(fraction(q) for q in t)
        l.close()
        direct=open_world(Path(tmp)/'direct.db',plan)
        end=run(direct,plan,cursor(plan,token(direct.genesis())),None,max_events=8)
        assert end['cursor']==final['cursor'] and end['inventory']==final['inventory']
        direct.close()
    assert counts['advances']==2 and counts['remaps']>0,counts
    assert all(counts[k]>0 for k in ('seam_water','seam_sediment','seam_carbon','exterior_water','exterior_sediment','exterior_carbon')),counts
    return dict(counts=counts,head=final['cursor']['head'],scope='serial open adjacent mixed support; native coast remains disjoint')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
