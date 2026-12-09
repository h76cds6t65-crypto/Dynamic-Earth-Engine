"""Reproduce bounded demographic scenario and paired helper benchmark."""
import json, tempfile, pathlib, time, statistics
from src import m0_v15 as m, demography as d, health as h
C=250_000_000

def experiment():
    with tempfile.TemporaryDirectory() as tmp:
        w=m.World(pathlib.Path(tmp)/'world.db'); out=[]
        def op(op,**a):
            s=w.snapshot();r=w.execute('coordinator',m.command(str(s['version']),s['version'],op,**a),s['generation']);record(op);return r
        def record(event):
            s=w.verify();v=s['civil']['villages'];out.append(dict(event=event,tick=s['tick'],version=s['version'],villages={k:dict(population=x['population'],adults=d.adults(x),dependents=sum(x['dependents']),health=d.distribution(x),next_work=h.capacity(x['health']),grain_g=x['grain_g'],consumed_g=x['consumed_g'],shortage_g=x['shortage_g'],harvest_g=x['harvest_g'],ledger=x['demography']) for k,x in v.items()},state_hash=m.digest(s),invariants='PASS'))
        record('initial');op('birth',village='A',count=2);op('step',to=C);op('migrate',village='A',destination='B',count=1,cohort='dependent',level=3);op('death',village='A',count=1,cohort='adult',level=4);op('step',to=2*C)
        b=w.snapshot()['civil']['villages']['B'];level=next(i for i,q in enumerate(b['dependents']) if q);op('mature',village='B',count=1,cohort='dependent',level=level);op('step',to=3*C);w.checkpoint();w.close();return out

def benchmark():
    v={'population':10000,'health':{'named_level':2,'anonymous':[1000]*4+[999]},'dependents':[1000]*5};q=5271;pairs=[]
    for i in range(5):
        row={};results={}
        for tag,f in ([('reference',d.reference_feed),('aggregate',d.feed)] if i%2==0 else [('aggregate',d.feed),('reference',d.reference_feed)]):
            t=time.perf_counter();r=[f(v,q,j) for j in range(100)];row[tag]=time.perf_counter()-t;results[tag]=r
        assert results['reference']==results['aggregate'];row['digest']=m.digest(results['reference']);pairs.append(row)
    return dict(population=10000,calls_per_trial=100,pairs=pairs,median_seconds={k:statistics.median(r[k] for r in pairs) for k in ('reference','aggregate')},scope='same-process isolated helper; expanded list reference, not prior engine or whole-world baseline')
if __name__=='__main__':print(json.dumps(dict(sequence=experiment(),benchmark=benchmark()),indent=2))
