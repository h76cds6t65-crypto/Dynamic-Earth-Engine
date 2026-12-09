"""Persisted delegation examples and bounded equivalent scheduler benchmark."""
import tempfile, pathlib, json, time, statistics, platform, sqlite3
from src import m0_v19 as r, delegation as d, road_land as land
from src.m0 import digest
C=d.CYCLE

def act(op,due,**args):return dict(op=op,due=due,args=args)
def build(key,plot,due):return act('build',due,project_id=key,plot=plot,kind='farm')
def send(w,actor,key,op,**args):
    s=w.snapshot();return w.execute(actor,r.command(key,s['version'],op,**args),s['generation'])
def plan(w,key,principal,actions,budget,expires):return send(w,'admin','create-'+key,'delegate',plan_id=key,principal=principal,actions=actions,budget=dict(d.zero(),**budget),expires=expires)
def status(s):return {k:[dict(status=a['status'],result=a['result']) for a in v['actions']] for k,v in s['delegations'].items()}
def trace(w,receipt):
    s=w.verify();r.invariant(s);return dict(tick_ns=s['tick'],version=s['version'],effects=receipt['effects'],delegations=status(s),budget={k:v['spent'] for k,v in s['delegations'].items()},contracts={k:v['status'] for k,v in s['trade']['contracts'].items()},projects={k:v['status'] for k,v in s['land']['projects'].items()},tokens=s['trade']['tokens'],material=land.summary(s['land'],s['natural']['sea']),state_hash=digest(s),owner_invariants='PASS')
def main():
    with tempfile.TemporaryDirectory() as tmp:
        w=r.World(pathlib.Path(tmp)/'world.db');out=[]
        try:
            plan(w,'farm','alice',[build('p','r3c2',C),build('q','r3c4',2*C)],dict(material_g=2,work_slots=2),4*C)
            plan(w,'seller','alice',[act('offer',C,contract_id='c',buyer='B',grain_g=2,price=3,expiry=4*C)],dict(grain_offer_g=2),4*C)
            out.append(trace(w,send(w,'coordinator','step1','step',to=C)))
            plan(w,'buyer','bob',[act('accept',2*C,contract_id='c')],dict(tokens=3),4*C)
            plan(w,'ship','alice',[act('dispatch',2*C,contract_id='c'),build('road','r3c4',3*C)],dict(cargo_g=2,material_g=2,work_slots=3),5*C)
            out.append(trace(w,send(w,'coordinator','step2','step',to=2*C)))
            out.append(trace(w,send(w,'alice','revoke-ship','revoke_delegate',plan_id='ship')))
            out.append(trace(w,send(w,'coordinator','step3','step',to=3*C)))
            out.append(trace(w,send(w,'coordinator','step4','step',to=4*C)))
            w.checkpoint();end=w.verify();assert end['trade']['contracts']['c']['status']=='DELIVERED';assert end['delegations']['farm']['actions'][1]['result']=='BUDGET';assert end['delegations']['ship']['actions'][1]['status']=='REVOKED'
        finally:w.close()
        w=r.World(pathlib.Path(tmp)/'world.db');assert w.verify()==end;w.close()
        w=r.World(pathlib.Path(tmp)/'bench.db')
        try:
            for i in range(32):plan(w,f'p{i:02}', 'alice',[build(f'p{i}-{j}','r3c2',j*C) for j in range(1,5)],{},5*C)
            s=w.verify();before=digest(s);plans=s['delegations'];n=1000;trials=[]
            for i in range(5):
                row={}
                for ref in ([True,False] if i%2==0 else [False,True]):
                    start=time.perf_counter_ns();results=[d.due_rows(plans,C,ref) for _ in range(n)];elapsed=time.perf_counter_ns()-start
                    row['reference' if ref else 'optimized']=dict(ns=elapsed,hash=digest(results));assert len(results[0])==32
                assert row['reference']['hash']==row['optimized']['hash'];trials.append(row)
            assert digest(w.verify())==before
            a,b=[statistics.median(t[k]['ns'] for t in trials) for k in ('reference','optimized')]
        finally:w.close()
    print(json.dumps(dict(experiment=out,reopen_equal=True,benchmark=dict(plans=32,actions=128,due=32,calls_per_trial=n,trials=trials,reference_median_ns=a,optimized_median_ns=b,reduction_pct=100*(a-b)/a),environment=dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,platform=platform.platform())),indent=2))
if __name__=='__main__':main()
