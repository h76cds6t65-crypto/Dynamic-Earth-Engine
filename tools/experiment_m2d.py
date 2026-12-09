"""Reproduce bounded M2d scenarios and paired equivalent summary microbenchmark."""
import json,time,statistics,tempfile,pathlib,platform,sqlite3,sys
from src import m0_v16 as w,land
from src.m0 import digest,Rejected
C=land.CYCLE

def experiment(mode):
    with tempfile.TemporaryDirectory() as tmp:
        x=w.World(pathlib.Path(tmp)/'world.db'); history=[]
        def act(op,actor='coordinator',**args):
            s=x.snapshot();r=x.execute(actor,w.command(str(s['version']),s['version'],op,**args),s['generation']);s=x.snapshot();n=s['natural'];v=s['civil']['villages'];q=land.summary(s['land'],n['sea']);
            history.append(dict(op=op,actor=actor,args=args,tick=s['tick'],state_hash=digest(s),receipt_hash=digest(r),land=q,projects=s['land']['projects'],population={k:a['population'] for k,a in v.items()},harvest_g={k:a['harvest_g'] for k,a in v.items()},shortage_g={k:a['shortage_g'] for k,a in v.items()},irrigation_out_ng=n['irrigation_out_ng'],water_error_ng=sum(n['water_ng'].values())-n['initial_ng']-n['rain_in_ng']-n['sea_in_ng']+n['sea_out_ng']+n['irrigation_out_ng'],solid_error_ng=sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())+n['sediment_out_ng']-n['initial_solid_ng'],grain_error_g=sum(a['grain_g']-a['harvest_g']+a['consumed_g'] for a in v.values())-16,material_error_g=sum(a['material_stock_g']+a['built_g'] for a in q.values())-2*land.INITIAL,token_error=sum(s['trade']['tokens'].values())-40))
        if mode in ('farm_baseline','farm_expanded'):
            act('birth',village='A',count=4);act('mature',village='A',count=4,cohort='dependent',level=2);act('sea_level',level_mm=5000);act('sea_level',level_mm=0)
            if mode=='farm_expanded':act('build','alice',project_id='f',village='A',plot='r3c2',kind='farm')
            for i in range(1,5):act('step',to=i*C)
        elif mode=='housing':
            act('build','alice',project_id='h',village='A',plot='r3c4',kind='house');act('step',to=C);act('migrate',village='B',destination='A',count=1,cohort='adult',level=4);act('sea_level',level_mm=5000);act('step',to=2*C);act('sea_level',level_mm=0)
        elif mode=='expiry':
            act('build','alice',project_id='h',village='A',plot='r3c4',kind='house');act('sea_level',level_mm=5000)
            for i in range(1,5):act('step',to=i*C)
            act('sea_level',level_mm=0);act('build','alice',project_id='h2',village='A',plot='r3c4',kind='house')
        s=x.verify();assert digest(s)==history[-1]['state_hash'];x.close();assert all(not row[k] for row in history for k in ('water_error_ng','solid_error_ng','grain_error_g','material_error_g','token_error'));return history

def benchmark():
    l=land.genesis()
    for j in range(60):
        k,p=('A','r3c2') if j%2==0 else ('B','r3c3');kind='farm' if j%3==0 else 'house';l['projects'][str(j)]=dict(village=k,plot=p,kind=kind,status='CANCELLED',work=1,created=0,finished=C,expiry=4*C)
    for k,p in [('A','r3c2'),('A','r3c4'),('B','r3c3'),('B','r3c5')]:
        kind='farm' if p in ('r3c2','r3c3') else 'house';l['projects'][p]=dict(village=k,plot=p,kind=kind,status='COMPLETE',work=land.RECIPES[kind][1],created=C,finished=2*C,expiry=5*C)
    n=w.genesis()['natural'];land.verify(l,n,2*C);sea=n['sea'];assert land.summary(l,sea)==land.reference_summary(l,sea)
    results=[]; funcs={'reference':land.reference_summary,'single_pass':land.summary};repeats=2000
    for i in range(5):
        row={}
        for mode in (('reference','single_pass') if i%2==0 else ('single_pass','reference')):
            f=funcs[mode];start=time.perf_counter_ns()
            for _ in range(repeats):q=f(l,sea)
            row[mode]=dict(seconds=(time.perf_counter_ns()-start)/1e9,digest=digest(q))
        assert row['reference']['digest']==row['single_pass']['digest'];results.append(row)
    return dict(projects=64,calls_per_trial=repeats,trials=results,medians={k:statistics.median(r[k]['seconds'] for r in results) for k in funcs})
if __name__=='__main__':
    print(json.dumps(dict(environment={'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'platform':platform.platform()},scenarios={k:experiment(k) for k in ('farm_baseline','farm_expanded','housing','expiry')},benchmark=benchmark()),indent=2,sort_keys=True))
