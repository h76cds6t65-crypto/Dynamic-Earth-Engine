"""Reproducible M2b scenario and isolated equivalent-summary timing."""
from src.m0_v13 import World,command
from src import logistics as l
from src.m0 import digest
import tempfile, pathlib, json, sys, time, statistics, random, platform

def scenario(mode):
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db');history=[]
        def op(actor,op,**a):
            s=w.snapshot();r=w.execute(actor,command(str(s['version']),s['version'],op,**a),s['generation']);s=w.snapshot();n=s['natural'];v=s['civil']['villages'];t=s['trade']
            row=dict(op=op,tick_ns=s['tick'],status=t['contracts'].get('lot',{}).get('status'),cargo_g=l.cargo(t),reserved_g={k:l.reserved_grain(t,k) for k in l.ACTORS},reserved_tokens={k:l.reserved_tokens(t,k) for k in l.ACTORS},tokens=t['tokens'],villages={k:{f:x[f] for f in ('grain_g','harvest_g','consumed_g','shortage_g','work_ns')} for k,x in v.items()},water_residual_ng=sum(n['water_ng'].values())-n['initial_ng']-n['rain_in_ng']-n['sea_in_ng']+n['sea_out_ng']+n['irrigation_out_ng'],solid_residual_ng=sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())+n['sediment_out_ng']-n['initial_solid_ng'],grain_residual_g=sum(x['grain_g']-x['harvest_g']+x['consumed_g'] for x in v.values())+l.cargo(t)-16,receipt_hash=digest(r))
            history.append(row);return row
        if mode!='baseline':
            op('alice','offer',contract_id='lot',seller='A',buyer='B',grain_g=4,price=3,expiry=l.CYCLE)
            op('bob','accept',contract_id='lot');op('alice','dispatch',contract_id='lot')
        if mode=='flood_hold':op('coordinator','sea_level',level_mm=5000)
        for i in range(1,9):
            op('coordinator','step',to=i*l.CYCLE)
            if i==2 and mode=='flood_hold':op('coordinator','sea_level',level_mm=0)
        h=w.checkpoint();w.verify();w.close();return dict(mode=mode,history=history,checkpoint=h)

def benchmark():
    rng=random.Random(20261209);t=l.genesis()
    for i in range(64):
        a,b=rng.choice([('A','B'),('B','A')]);t['contracts'][str(i)]=dict(seller=a,buyer=b,grain_g=rng.randrange(1,9),price=rng.randrange(1,21),status=rng.choice(l.LIVE+l.TRANSIT+('DELIVERED','EXPIRED','WITHDRAWN')))
    expected=l.reference_totals(t);assert expected==l.totals(t);out=[]
    for i in range(5):
        pair={}
        for name,fn in ((('reference',l.reference_totals),('one_pass',l.totals)) if i%2==0 else (('one_pass',l.totals),('reference',l.reference_totals))):
            start=time.perf_counter_ns()
            for _ in range(2000):r=fn(t)
            pair[name]=(time.perf_counter_ns()-start)/1e9;assert r==expected
        out.append(pair)
    return dict(workload='64 synthetic contract summary rows, not an executable world; 2000 calls per run',pairs=out,median={k:statistics.median(x[k] for x in out) for k in out[0]},result_hash=digest(expected),python=sys.version,platform=platform.platform(),scope='same-process isolated helper; not fresh process, peak memory or whole-world timing')

if __name__=='__main__':print(json.dumps({'scenarios':[scenario(x) for x in ('baseline','trade','flood_hold')],'benchmark':benchmark()},indent=2))
