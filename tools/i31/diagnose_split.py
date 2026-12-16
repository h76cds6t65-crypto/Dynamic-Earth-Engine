"""Read-only diagnostic: instrument the pinned worker's error text only."""
import hashlib,json,sqlite3,sys
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import digest
import m1_coast_transport as t
p=Path(sys.argv[1]);out=Path(sys.argv[2]);before=hashlib.sha256(p.read_bytes()).hexdigest()
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db: s=json.loads(db.execute('SELECT state FROM state21').fetchone()[0]); chain=db.execute('SELECT chain FROM state21').fetchone()[0]
d.verify(s,4);assert s['tick']==750000000
source=t.source
def instrument():
    raw=source();needle='source=source.slice(0,start)+body+source.slice(end);';assert raw.count(needle)==1
    changes=[('check(x>0&&x<=m,"split")','check(x>0&&x<=m,"split x="+x+" m="+m+" packet="+JSON.stringify(l))'),('layer(c.A,c.B,withdrawal[i],deposit[i],c.target)','(()=>{try{return layer(c.A,c.B,withdrawal[i],deposit[i],c.target)}catch(e){throw Error(e.message+" cell="+i)}})()')]
    insert='\n'.join('replace('+json.dumps(a)+','+json.dumps(b)+');' for a,b in changes)+'\n'
    return raw.replace(needle,insert+needle)
t.source=instrument
x=s['coast'];steps=0;failure=None
try:
    with t.Transport():
        while x['tick']<760000000:
            dt=min(760000000-x['tick'],d.cfl_bound(x))
            try:y,r,_,_,_=d.trial(x,dt)
            except Exception as e:
                failure=dict(tick=x['tick'],dt=dt,error=str(e),type=type(e).__name__,pre_state=digest(x),cell390=x['cells'][390],opening_zero_packets=sum(m==0 for c in x['cells'] for _,m in c['active']+c['substrate']));break
            x=y;steps+=1
finally:t.source=source
assert hashlib.sha256(p.read_bytes()).hexdigest()==before
assert failure is not None
# Test only a detached candidate from the captured failure opening; no durable mutation.
class ZeroView(t.Transport):
    def request(self,inp):
        removed=0
        for c in inp['cells']:
            for key in ('A','B'):
                old=c[key];new=[p for p in old if any(v!=0 for v in p[1])]
                removed+=len(old)-len(new);assert [p for p in old if any(p[1])]==new;c[key]=new
        self.removed=removed
        return super().request(inp)
fixed=[];fixed_error=None
with ZeroView() as tr:
    y=x
    while y['tick']<760000000:
        try:
            nxt,r,_,_,_=d.trial(y,min(760000000-y['tick'],d.cfl_bound(y)))
            d.c.verify(nxt);fixed.append(dict(start=y['tick'],end=nxt['tick'],zero_packets_removed=tr.removed,max_projection_ng=r['max_projection_ng'],max_momentum=max(r['external_momentum_residual'])))
            y=nxt
        except Exception as e:fixed_error=str(e);break
assert hashlib.sha256(p.read_bytes()).hexdigest()==before
result=dict(opening_tick=s['tick'],diagnostic_accepted_steps=steps,failure=failure,source_db_sha256=before,chain=chain,opening_unchanged=True,scope='detached read-only error instrumentation, no authority commit',zero_view_candidate=dict(steps=fixed,closing_tick=y['tick'],error=fixed_error,not_activated=True))
out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result))
