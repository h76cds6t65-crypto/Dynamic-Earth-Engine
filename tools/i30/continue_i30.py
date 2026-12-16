"""Continue only the same I30 identity after full structural audit; not full physical reopen."""
import json,sys,time
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import digest
from m1_coast_gate_diagnostics import inspect
from m1_coast_transport import Transport
f=int(sys.argv[1]);root=Path(sys.argv[2]);budget=float(sys.argv[3]);path=root/f'f{f}.sqlite'
opening=inspect(path);d.check_sources()
class W(d.World):
    def verify(self):
        s=self.snapshot();d.verify(s,self.factor);assert s['tick']==opening['tick'] and self.row()[1]==opening['chain'] and digest(s)==opening['state_hash'];return s
start=time.monotonic();failure=None;rows=[]
with Transport():
    w=W(path,f)
    try:
        while time.monotonic()-start<budget:
            s=w.snapshot();end=min(s['tick']+10_000_000,1_000_000_000)
            if end==s['tick']:break
            before=(digest(s),w.row()[1]);cmd=d.command(f,f'step-{end}',s['version'],'step',to=end)
            try:r=w.execute('coordinator',cmd,1)
            except Exception as e:
                failure=dict(type=type(e).__name__,message=str(e),target_ns=end,atomic_unchanged=before==(digest(w.snapshot()),w.row()[1]));break
            x=w.snapshot()['coast'];ww,mm=d.b.totals(x['cells']);assert ww==x['initial'][0]+x['rain']+x['sea_in']-x['sea_out'] and mm+x['solid_out']==x['initial'][1]
            rows.append(dict(tick=end,steps=len(r['effects']),changes=sum(len(e['receipt']['donor_rounding']) for e in r['effects']),water_residual_ng=0,solid_residual_ng=0));print(f,end,rows[-1]['changes'],flush=True)
        s=w.snapshot()
    finally:w.close()
result=dict(opening={k:v for k,v in opening.items() if k!='timeline'},final_tick=s['tick'],failure=failure,rows=rows,scope='same I30 candidate, full structural audit; no physical history splice; full reopen not run',elapsed_s=time.monotonic()-start)
(root/f'f{f}.continue-{opening["tick"]}.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
