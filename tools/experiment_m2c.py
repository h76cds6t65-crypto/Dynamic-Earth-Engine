"""Eight-cycle synthetic health feedback and isolated equivalent cohort benchmark."""
from src.m0_v14 import World,command
from src import health as h,logistics as l
from src.m0 import digest
import tempfile,pathlib,json,time,statistics,sys,platform

def scenario(mode):
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db'); history=[]
        def op(op,actor='coordinator',**a):
            s=w.snapshot();r=w.execute(actor,command(str(s['version']),s['version'],op,**a),s['generation']);s=w.snapshot();n=s['natural'];v=s['civil']['villages'];t=s['trade']
            row=dict(op=op,tick_ns=s['tick'],villages={k:dict(**{f:x[f] for f in ('population','grain_g','harvest_g','consumed_g','shortage_g','work_ns','capacity_slots','loading_slots')},health_distribution=h.distribution(x['health']),named_level=x['health']['named_level'],next_slots=h.capacity(x['health'])) for k,x in v.items()},tokens=t['tokens'],cargo_g=l.cargo(t),water_residual_ng=sum(n['water_ng'].values())-n['initial_ng']-n['rain_in_ng']-n['sea_in_ng']+n['sea_out_ng']+n['irrigation_out_ng'],solid_residual_ng=sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())+n['sediment_out_ng']-n['initial_solid_ng'],grain_residual_g=sum(x['grain_g']-x['harvest_g']+x['consumed_g'] for x in v.values())+l.cargo(t)-16,receipt_hash=digest(r),effects=r['effects'])
            assert row['water_residual_ng']==row['solid_residual_ng']==row['grain_residual_g']==0 and sum(t['tokens'].values())==40
            history.append(row)
        if mode=='trade':
            op('offer','alice',contract_id='lot',seller='A',buyer='B',grain_g=4,price=3,expiry=l.CYCLE);op('accept','bob',contract_id='lot');op('dispatch','alice',contract_id='lot')
        if mode in ('flood','recede'):op('sea_level',level_mm=5000)
        for i in range(1,9):
            op('step',to=i*l.CYCLE)
            if mode=='recede' and i==3:op('sea_level',level_mm=0)
        check=w.checkpoint();w.verify();w.close();return dict(mode=mode,history=history,checkpoint=check)

def bench():
    a={'named_level':2,'anonymous':[2000,2000,2000,2000,1999]};expected=h.expanded_reference(a,5271,1);assert h.feed(a,5271,1)==expected
    pairs=[]
    for i in range(5):
        row={}
        for name,fn in ((('expanded',h.expanded_reference),('cohort',h.feed)) if i%2==0 else (('cohort',h.feed),('expanded',h.expanded_reference))):
            t=time.perf_counter_ns()
            for _ in range(100):result=fn(a,5271,1)
            row[name]=(time.perf_counter_ns()-t)/1e9;assert result==expected
        pairs.append(row)
    return dict(pairs=pairs,median={k:statistics.median(x[k] for x in pairs) for k in pairs[0]},expected_hash=digest(expected),workload='100 calls, 10,000 synthetic people, fixed input; same-process alternating order',python=sys.version,platform=platform.platform(),scope='isolated allocation only, no cold or RSS')
if __name__=='__main__':print(json.dumps(dict(scenarios=[scenario(x) for x in ('baseline','trade','flood','recede')],benchmark=bench()),indent=2))
