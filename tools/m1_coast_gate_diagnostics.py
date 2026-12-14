"""Read-only cumulative export diagnostics; not a substitute for physics replay."""
import hashlib,json,sqlite3,sys
from pathlib import Path
from src.m0 import canonical,digest

def inspect(path):
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        raw,chain,identity=db.execute('SELECT state,chain,identity FROM state21').fetchone()
        s=json.loads(raw);prev='0'*64;version=0;clock=0;total=0;timeline={0:0};rows=0;faces=0;solid=0
        for v,a,k,p,r,h in db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version'):
            cmd=json.loads(p);receipt=json.loads(r);version+=1;rows+=1
            assert (v,k,p,r)==(version,cmd['key'],canonical(cmd),canonical(receipt))
            prev=digest([prev,a,cmd,receipt]);assert prev==h
            assert db.execute('SELECT receipt FROM outbox21 WHERE version=?',(v,)).fetchone()==(r,)
            for e in receipt['effects']:
                q=e['receipt']
                if e.get('kind')=='sea_level':
                    total+=sum(x['solid_out_ng'] for x in q['rows']);timeline[clock]=total
                else:
                    assert e['start']==clock and e['end']>clock
                    clock=e['end'];total+=sum(x['solid_out_ng'] for x in q['coast']['rows']);timeline[clock]=total
                    faces+=len(q['water']);solid+=len(q['solid'])
            assert receipt['tick']==clock
        assert db.execute('SELECT COUNT(*) FROM outbox21').fetchone()[0]==rows
        assert clock==s['tick'] and version==s['version'] and prev==chain and total==s['coast']['solid_out']
        assert receipt['state_hash']==digest(s) if rows else True
        data=path.read_bytes()
        return dict(tick=clock,version=version,chain=chain,state_hash=digest(s),solid_out_ng=total,faces=faces,solid_rows=solid,db_bytes=len(data),db_sha256=hashlib.sha256(data).hexdigest(),timeline=timeline)

def run(root):
    data={f:inspect(root/f'f{f}.sqlite') for f in (1,2,4)}
    ticks=sorted(set.intersection(*(set(r['timeline']) for r in data.values())))
    latest=ticks[-1];values=[data[f]['timeline'][latest] for f in (1,2,4)]
    a,b,c=values;gap=abs(c-b);prev=abs(b-a)
    complete=all(r['tick']==1_000_000_000 for r in data.values()) and latest==1_000_000_000
    return dict(status='COMPLETE_GATE_EVALUATED' if complete else 'INCOMPLETE_GATE_NOT_EVALUATED',common_time_ns=latest,common_samples=len(ticks),exports_ng=values,diagnostic_relative=gap/c if c else None,diagnostic_strict_shrink=gap<prev,gate_pass=(c>0 and gap<prev and gap*10<=c) if complete else None,rows={str(f):{k:v for k,v in r.items() if k!='timeline'} for f,r in data.items()},scope='single receipt scan per database; structural chain and export reconstruction only, not physics replay')
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
