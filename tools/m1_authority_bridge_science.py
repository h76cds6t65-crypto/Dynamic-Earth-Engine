"""Deterministic native closed-bridge study, not the original coastal gate."""
import json, tempfile
from pathlib import Path
from src import m1_authority_bridge as b, m0_v19 as old
from src.m0 import digest

DT=2_500_000


def run():
    x=b.genesis('physical')['natural']; opening=b.copy(x); y=b.copy(x)
    gross={k:0 for k in 'EDBT'}; directions={k:[0,0] for k in 'BT'}; projection=momentum=0.; counts=[0,0]; trace=[]; water_faces=solid_rows=0
    for i in range(16):
        x,r,c=b.physical_step(x,i*DT,(i+1)*DT,i); y,q,d=b.physical_step(y,i*DT,(i+1)*DT,i,cached=False)
        assert x==y and r==q
        counts[0]+=d; counts[1]+=c; projection=max(projection,r['max_projection_ng']); momentum=max(momentum,*r['momentum_residual']); water_faces+=len(r['water']); solid_rows+=len(r['solid'])
        for row in r['solid']:
            k=row['kind']; gross[k]+=row['amount_ng']
            if k in directions: directions[k][row['axis']]+=row['amount_ng']
        trace.append({'step':i+1,'state_hash':digest(x),'receipt_hash':digest(r)})
    rest=b.genesis('physical')['natural']; rest['cells']=b.initial_cells(True); rest0=b.copy(rest); rest_trace=[]
    for i in range(8):
        rest,r,_=b.physical_step(rest,i*DT,(i+1)*DT,i); rest_trace.append(digest(r))
    max_dz=max(abs(b.geometry(c)[0]-b.geometry(a)[0]) for a,c in zip(opening['cells'],x['cells']))
    rest_max_q=max(abs(v) for c in rest['cells'] for v in c['q'])
    assert all({k:v for k,v in a.items() if k!='q'}=={k:v for k,v in c.items() if k!='q'} for a,c in zip(rest0['cells'],rest['cells']))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); w=b.World(p/'physical.db')
        committed=[]
        try:
            for i in range(16):
                cmd=b.command('physical',str(i),i,'step',to=(i+1)*DT); r=w.execute('coordinator',cmd,1)
                assert w.snapshot()['natural']==(x if i==15 else w.snapshot()['natural'])
                assert digest(r['effects'][0])==trace[i]['receipt_hash']; assert digest(w.snapshot()['natural'])==trace[i]['state_hash']
                committed.append(digest(r))
            cp=w.checkpoint(); final=w.verify(); assert final['natural']==x
        finally:w.close()
        w=b.World(p/'physical.db')
        try:assert w.verify()==final and w.checkpoint()==cp
        finally:w.close()
        a=old.World(p/'schema19.db',profile='natural'); w=b.World(p/'legacy.db','legacy'); legacy=[]
        try:
            for i,(op,args) in enumerate([('sea_level',{'level_mm':5000}),('sea_level',{'level_mm':0}),('step',{'to':DT}),('step',{'to':2*DT})]):
                r=a.execute('coordinator',old.command(str(i),i,op,profile='natural',**args),1); q=w.execute('coordinator',b.command('legacy',str(i),i,op,**args),1)
                assert a.snapshot()==w.snapshot() and r['effects']==q['effects'] and r['state_hash']==q['state_hash']; legacy.append(r['state_hash'])
            assert a.verify()==w.verify()
        finally:a.close(); w.close()
    return dict(status='LOCAL_AUTHORITY_BRIDGE_PASS_NOT_ACTIVATED',scope='closed fully wet diagnostic, factor2 historical geometry, one explicit quartz class; original coastal gate NOT_RUN',initial_totals_ng=opening['initial_totals_ng'],final_totals_ng=list(b.totals(x['cells'])),diagonal=dict(steps=16,dt_ns=DT,water_faces=water_faces,solid_rows=solid_rows,gross_ng=gross,direction_ng=directions,max_projection_ng=projection,max_momentum_residual=momentum,max_bed_change_m=max_dz,property_calls=counts,cache_trace_exact=True,state_hash=digest(x),trace=trace),rest=dict(steps=8,stocks_exact=True,max_q=rest_max_q,state_hash=digest(rest),receipt_hashes=rest_trace),persistent=dict(commits=16,exact_pure_step=True,reopen_exact=True,checkpoint=cp,state_hash=digest(final),receipt_hashes=committed),legacy=dict(commands=4,actual_schema19_exact=True,state_hashes=legacy),formal_changes=0)


if __name__=='__main__': print(json.dumps(run(),sort_keys=True,indent=2))
