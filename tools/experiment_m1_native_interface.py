"""Matched native support in actual world ledger; no claim of physical coupling."""
from fractions import Fraction as F
from dataclasses import replace
from pathlib import Path
import json,tempfile
from src.r02_independent_support import Patch
from src.r02_epoch_morph import support,state_for
from src.r02_nonflat_feedback import bed_geometry
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.r02_epoch_ledger import token
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_native_interface import geometry,cell_view,inspect
from tools.experiment_r02_epoch_workers import pools
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import DT,reject

CFG=dict(patch='A',frame='local-static-north-up-v1')
def pair_for(axis):
    if axis==0:return (Patch('A',5,1,1000,(10000,0),frozenset({(0,0)})),Patch('B',10,2,500,(12000,0),frozenset({(0,0)})))
    return (Patch('A',1,5,1000,(0,-10000),frozenset({(0,0)})),Patch('B',2,10,500,(0,-12000),frozenset({(0,0)})))

def science():
    counts=dict(geometry=0,strips=0,guards=0,advances=0,remaps=0,reopens=0,packet_views=0)
    for axis in (0,1):
        pair=pair_for(axis)
        for factor in (1,2,4):
            g=geometry(factor,pair,CFG);counts['geometry']+=1;counts['strips']+=len(g['rows'])
            assert fraction(g['length'])==5
            for row in g['rows']:
                assert row['normal']==([1,0] if axis==0 else [0,-1]) and row['native_sign']==1
    # Verify exact packet capacity and opposite y-axis, including both layers.
    v=cell_view(dict(active=[[0,10**12],[1,10**12]],substrate=[[2,10**12]],base_m=0.,target_ng=2*10**12,
        water_ng=10**15,pore_ng=0,susp_ng=10**12,q=[.25,.5]),F(1))
    assert tuple(map(fraction,v['momentum']))==(F(1,4),F(-1,2))
    assert fraction(v['height'])==F(1,1600)+F(1,1590)+F(1,1325)
    counts['packet_views']+=1
    pair=pair_for(0);_,m=support(pair);areas=tuple(map(F,m.areas));b=tuple(2*a for a in areas);d=tuple(-v/(1600*a) for v,a in zip(b,areas));p=tuple(g[1] for g in bed_geometry(m,b,d))
    x=tuple((F(0),)*4 if k.startswith('A:') else (a/4,a*F(2,25),F(0),a/2) for k,a in zip(m.keys,areas))
    phys=state_for(pair,0,0,x,b,p,d)
    closed=carbon_initial(amr_initial(phys,config(pair,m,max_cells=len(m.keys)+7,low=F(0),high=F(1,100),protected=('A:r0c0','B:r0c0'))),tags(x,b,p),mode='amr')
    exterior=dict(patch='A',stage=wire(F(1,2)),sediment=wire(F(0)),dissolved=wire(F(0)),solid_fraction=wire(F(0)))
    counts['guards']+=reject(lambda:manifest(1,closed,DT,DT,native_interface=CFG,regional_open=exterior),'native seam also exterior')
    counts['guards']+=reject(lambda:geometry(1,(replace(pair[0],origin=(9998,0)),pair[1]),CFG),'overlap')
    counts['guards']+=reject(lambda:geometry(1,pair,dict(CFG,frame='unknown')),'frame')
    plan=manifest(1,closed,DT,2*DT,native_interface=CFG)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'world.db';l=open_world(path,plan);start=cursor(plan,token(l.genesis()))
        with pools() as workers:
            first=run(l,plan,start,workers,max_events=1)
            l.close();l=open_world(path,plan)
            final=run(l,plan,start,workers,recover=True,max_events=8)
            assert final['status']=='COMPLETE'
        for raw, in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);r=e['receipt']['native_interface']
            assert r['closing']==inspect(e['state'],CFG) and r['closing']['status']=='MATCHED_SUPPORT_NO_EXCHANGE'
            counts['advances' if e['kind']=='advance' else 'remaps']+=1
            if e['kind']=='remap':assert r['opening']['native_projection']==r['closing']['native_projection']
        l.close();counts['reopens']+=1
    assert counts['advances']==2 and counts['remaps']>0,counts
    return dict(counts=counts,head=final['cursor']['head'],scope='matched geometry and packet projection bound to existing world events; no exchange')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
