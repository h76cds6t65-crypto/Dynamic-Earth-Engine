"""Structural and receipt audit (not a substitute for physical replay)."""
import json,sqlite3,sys,hashlib
from pathlib import Path
from src import m1_coast_durable as d
from m1_coast_gate_diagnostics import run
root=Path(sys.argv[1]);summary=run(root);result={}
for f in (1,2,4):
    p=root/f'f{f}.sqlite';groups=capped=changes=steps=retries=removed=0;maxdelta=maxproj=maxmom=0.;changed_ticks=[]
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        s=json.loads(db.execute('SELECT state FROM state21').fetchone()[0]);d.verify(s,f);x=s['coast'];w,m=d.b.totals(x['cells']);assert w==x['initial'][0]+x['rain']+x['sea_in']-x['sea_out'] and m+x['solid_out']==x['initial'][1]
        for raw, in db.execute('SELECT receipt FROM journal21 ORDER BY version'):
            for e in json.loads(raw)['effects']:
                if 'start' not in e:continue
                r=e['receipt'];q=r['donor_cap'];assert 0<=q['max_worker_delta_ng']<=.25 and 0<=q['capped']<=q['groups'] and len(q['audit_hash'])==64
                removed+=r['zero_packets_removed'];groups+=q['groups'];capped+=q['capped'];steps+=1;retries+=len(e['rejected_ns']);changes+=len(r['donor_rounding']);maxdelta=max(maxdelta,q['max_worker_delta_ng']);maxproj=max(maxproj,r['max_projection_ng']);maxmom=max(maxmom,*r['external_momentum_residual'])
                if r['donor_rounding']:changed_ticks.append([e['start'],len(r['donor_rounding'])])
    result[str(f)]=dict(zero_packets_removed=removed,groups=groups,capped=capped,changed_payments=changes,steps=steps,retries=retries,max_worker_delta_ng=maxdelta,max_projection_ng=maxproj,max_external_momentum_residual=maxmom,water_residual_ng=0,solid_residual_ng=0,changed_ticks=changed_ticks)
print(json.dumps(dict(summary=summary,receipt_audit=result),sort_keys=True,indent=2))
