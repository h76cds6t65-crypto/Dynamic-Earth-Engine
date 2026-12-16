import json,hashlib,sqlite3,sys
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import digest
from m1_coast_transport import Transport
p=Path(sys.argv[1]);pin='9780bcf8e1532a0edd94550aaef95fbf29ebb407a39737e92202bb4b2b2875d9'
assert hashlib.sha256(p.read_bytes()).hexdigest()==pin
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:s=json.loads(db.execute('SELECT state FROM state21').fetchone()[0])['coast']
assert s['tick']==560000000;before=digest(s)
with Transport():x,rs,_=d.advance(s,570000000)
assert digest(s)==before and hashlib.sha256(p.read_bytes()).hexdigest()==pin
w,m=d.b.totals(x['cells']);assert w==x['initial'][0]+x['rain']+x['sea_in']-x['sea_out'] and m+x['solid_out']==x['initial'][1]
print(json.dumps(dict(opening=s['tick'],closing=x['tick'],steps=len(rs),groups=sum(r['receipt']['donor_cap']['groups'] for r in rs),capped=sum(r['receipt']['donor_cap']['capped'] for r in rs),max_worker_delta_ng=max(r['receipt']['donor_cap']['max_worker_delta_ng'] for r in rs),changes=[(r['start'],r['receipt']['donor_rounding']) for r in rs if r['receipt']['donor_rounding']],water_residual_ng=0,solid_residual_ng=0,max_projection_ng=max(r['receipt']['max_projection_ng'] for r in rs),max_momentum=max(max(r['receipt']['external_momentum_residual']) for r in rs),opening_unchanged=True,closing_pin=digest(x)),sort_keys=True))
