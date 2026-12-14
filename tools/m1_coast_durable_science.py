"""Deterministic native short authority histories, not the M1 gate."""
import json, tempfile
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import digest, canonical


def run():
    rows=[];calls=[0,0]
    with tempfile.TemporaryDirectory() as tmp:
        for f in (1,2,4):
            path=Path(tmp)/str(f);w=d.World(path,f);receipts=[]
            try:
                for i,(op,args) in enumerate([('sea_level',{'level_mm':5000}),('sea_level',{'level_mm':0}),('step',{'to':2_500_001}),('step',{'to':5_000_000})]):
                    receipts.append(w.execute('coordinator',d.command(f,str(i),i,op,**args),1))
                s=w.snapshot();cp=w.checkpoint();assert w.verify()==s
                journal=w.db.execute('SELECT COUNT(*) FROM journal21').fetchone()[0];outbox=w.db.execute('SELECT COUNT(*) FROM outbox21').fetchone()[0]
            finally:w.close()
            w=d.World(path,f)
            try:assert w.snapshot()==s and w.checkpoint()==cp
            finally:w.close()
            seq=[v for r in receipts[2:] for v in r['effects']];x=s['coast'];water,solid=d.b.totals(x['cells']);gross={k:0 for k in ('E','D','B','T','dry')}
            for v in seq:
                for r in v['receipt']['solid']:gross[r['kind']]+=r['amount_ng']
            rows.append(dict(factor=f,commands=journal,outbox=outbox,tick=s['tick'],checkpoint=cp,state=digest(s),receipts=[digest(r) for r in receipts],dt_ns=[v['end']-v['start'] for v in seq],rejections=sum(len(v['rejected_ns']) for v in seq),face_rows=sum(len(v['receipt']['water']) for v in seq),solid_rows=sum(len(v['receipt']['solid']) for v in seq),water_residual_ng=water-x['initial'][0]-x['rain']-x['sea_in']+x['sea_out'],solid_residual_ng=solid+x['solid_out']-x['initial'][1],solid_out_ng=x['solid_out'],gross_ng=gross,max_projection_ng=max(v['receipt']['max_projection_ng'] for v in seq),max_momentum_residual=max(max(v['receipt']['external_momentum_residual']) for v in seq)))
    s=d.c.genesis(1);s,_=d.c.change(s,5000);s,_=d.c.change(s,0)
    a,r,k=d.advance(s,5_000_000);z,q,j=d.advance(s,5_000_000,False);assert (a,r)==(z,q);calls=[j,k]
    v=next(x for x in s['cells'] if x['id']=='r0c2');v['q']=[300*v['water_ng']/(d.c.RHO*d.c.KG),0];before=canonical(s)
    a,r,k,dt,reject=d.trial(s,d.CAP);assert (a,r,k)==d.c.step(s,dt) and canonical(s)==before
    bound=d.cfl_bound(s);_,_,_,paid,other=d.trial(s,bound);assert not other
    return dict(status='LOCAL_DURABLE_COAST_PASS_NOT_ACTIVATED',rows=rows,cache=dict(calls=calls,trace_exact=True),retry=dict(scope='constructed 300m/s opening, not original scenario',rejected_ns=reject,accepted_ns=dt,preflight_ns=paid,preflight_rejects=other,opening_immutable=True),formal_changes=0,full_gate='NOT_RUN')


if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
