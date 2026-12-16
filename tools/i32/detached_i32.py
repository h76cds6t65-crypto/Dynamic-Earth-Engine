"""Read-only diagnostic, not a durable continuation."""
import hashlib,json,sqlite3,sys,copy
from pathlib import Path
from src import m1_coast_durable as d,m1_authority_coast as c
from src.m0 import digest
from m1_coast_transport import Transport
p=Path(sys.argv[1]);before=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert before=='fdc7c87b9e9c315e224c4b98378fb3a1d02b7d29a1f7fd18867353f4c2cc32f2'
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:s=json.loads(db.execute('SELECT state FROM state21').fetchone()[0])['coast']
assert s['tick']==750000000;old=digest(s);x=copy.deepcopy(s);removed=0
for cell in x['cells']:
    for k in ('active','substrate'):
        v=c.positive_packets(cell[k]);removed+=len(cell[k])-len(v);cell[k]=v
c.verify(x);assert c.b.totals(x['cells'])==c.b.totals(s['cells']);d.check_sources()
with Transport():y,rows,_=d.advance(x,760000000)
assert digest(s)==old and hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==before
c.verify(y)
print(json.dumps(dict(scope='detached diagnostic only',opening=s['tick'],closing=y['tick'],opening_zero_packets_removed=removed,steps=len(rows),removed_during_projection=sum(r['receipt']['zero_packets_removed'] for r in rows),max_projection_ng=max(r['receipt']['max_projection_ng'] for r in rows),max_momentum=max(max(r['receipt']['external_momentum_residual']) for r in rows),retries=sum(len(r['rejected_ns']) for r in rows),water_solid_residual_ng=[0,0],source_unchanged=True),sort_keys=True))
