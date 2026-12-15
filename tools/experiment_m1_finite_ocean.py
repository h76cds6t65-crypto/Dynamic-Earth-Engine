"""I16 finite pool in the existing world ledger, true worker vs serial replay."""
from fractions import Fraction as F
from pathlib import Path
import tempfile,json
from src.r02_epoch_morph import state_for
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.r02_epoch_ledger import token
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_joint_authority import propose,commit_proposal,inventory
from src.m1_finite_ocean import unpack,settle_window
from tools.experiment_r02_epoch_workers import pools
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import DT,reject

def fixture():
    pair,m,x,b,p,d=next(iter(compatible()))
    x=tuple(v[:3]+(v[0]*F(2),) for v in x)
    phys=state_for(pair,0,0,x,b,p,d)
    return carbon_initial(amr_initial(phys,config(pair,m,max_cells=len(m.keys)+7,low=F(0),high=F(1,100),protected=('A:r0c0','B:r0c0'))),tags(x,b,p),mode='amr')

def cfg(w=F(1,20),area=F(1,10),datum=F(0),patches=None):
    return dict(patches=['A','B'] if patches is None else patches,pool=dict(water=wire(w),sediment=wire(w*3),area=wire(area),datum=wire(datum),dissolved=wire(w/20),suspended=wire(w*3/10)))

def science():
    closed=fixture();counts=dict(cases=0,advances=0,remaps=0,stage_changes=0,water_import=0,water_export=0,carbon_import=0,carbon_export=0,reopens=0,guards=0,overspend=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,c in enumerate((cfg(),cfg(w=F(1,80)),)):
            plan=manifest(1,closed,DT,2*DT,regional_open=c)
            serial=open_world(Path(tmp)/f's{i}.db',plan);start=cursor(plan,token(serial.genesis()))
            result=run(serial,plan,start,None,max_events=8);body=serial.verify(tuple(result['cursor']['head']))
            assert result['status']=='COMPLETE'
            for raw, in serial.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
                e=json.loads(raw);r=e['receipt']
                if e['kind']=='remap':
                    counts['remaps']+=1;assert r['opening']['ocean_water_m3']==r['closing']['ocean_water_m3'];continue
                counts['advances']+=1;f=r['closed']['finite_ocean'];p0,_,_=unpack(f['opening']);p1,_,_=unpack(f['closing'])
                assert f['closing']==e['state']['regional_open']
                counts['stage_changes']+=p0.water!=p1.water
                g=tuple(map(fraction,f['gross']))
                counts['water_import']+=bool(g[0]);counts['water_export']+=bool(g[1])
                counts['carbon_import']+=any(map(fraction,f['carbon_import']));counts['carbon_export']+=any(map(fraction,f['carbon_export']))
                for a,b in (('closed_water_m3','ocean_water_m3'),('closed_solid_kg','ocean_solid_kg'),('closed_carbon_kg','ocean_carbon_kg')):
                    assert sum(fraction(r['opening'][k]) for k in (a,b))==sum(fraction(r['closing'][k]) for k in (a,b))
            serial.close()
            path=Path(tmp)/f'p{i}.db';parallel=open_world(path,plan)
            with pools() as workers:
                first=run(parallel,plan,start,workers,max_events=1)
                parallel.close();parallel=open_world(path,plan)
                final=run(parallel,plan,start,workers,recover=True,max_events=8)
                assert final['cursor']==result['cursor'] and final['inventory']==result['inventory']
                assert parallel.verify(tuple(final['cursor']['head']))==body
            counts['reopens']+=1;counts['cases']+=1;heads.append(result['cursor']['head'][-1]);parallel.close()
        # Keep the same opening stage and concentrations, but shrink the finite pool.
        tiny=cfg(w=F(1,10**8),area=F(1,5*10**7))
        plan=manifest(1,closed,DT,DT,regional_open=tiny);path=Path(tmp)/'tiny.db';l=open_world(path,plan);h=token(l.genesis());before=path.read_bytes()
        with pools() as workers:
            counts['overspend']+=reject(lambda:propose(l,h,DT,workers),'shared reservoir opening donor budget')
        assert path.read_bytes()==before
        counts['overspend']+=reject(lambda:l.commit(h,'advance',dict(opening=__import__('src.r02_epoch_ledger',fromlist=['pin']).pin(l.genesis()['state']),dt_ns=DT)),'shared reservoir opening donor budget')
        assert path.read_bytes()==before;l.close()
    counts['guards']+=reject(lambda:unpack(cfg(patches=['A','A'])))
    bad=cfg();bad['pool']['suspended']=wire(F(10));counts['guards']+=reject(lambda:unpack(bad))
    # Zero net is not permission to spend the same opening stock twice.
    counts['guards']+=reject(lambda:settle_window(cfg(),(F(0),)*4,(F(1),F(1),F(0),F(0)),()),'shared reservoir opening donor budget')
    assert counts['advances']==4 and counts['remaps']>0 and counts['stage_changes']==4 and counts['water_import'] and counts['water_export'] and counts['carbon_import'] and counts['carbon_export'],counts
    return dict(counts=counts,heads=heads,scope='finite stationary well-mixed ocean, real workers and serial replay, shared opening budget')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
