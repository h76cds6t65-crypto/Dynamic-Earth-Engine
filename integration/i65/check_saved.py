"""Read-only structural/byte check, not a fresh physical replay."""
import hashlib,json,sqlite3,sys
from pathlib import Path
from contextlib import closing
from itertools import zip_longest
from fractions import Fraction as F

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def check(p):
    checks={}
    for name in ('f1','f2','f4','f1_resume'):
        r=json.loads((p/(name+'.json')).read_text());db=p/(name+'.sqlite')
        assert sha(db)==r['db_sha256'] and db.stat().st_size==r['db_bytes'] and (p/(name+'.exit')).read_text().strip()=='0'
        assert json.loads((p/(name+'.log')).read_text().splitlines()[-1])==r
        with closing(ro(db)) as c:
            assert c.execute('pragma integrity_check').fetchone()==('ok',) and not c.execute('pragma foreign_key_check').fetchall()
            prior=None;t=0;n=0
            for seq,h,raw in c.execute('select seq,hash,body from epoch_events order by seq'):
                b=json.loads(raw);assert seq==n==b['seq'] and b['prior']==prior and h==hashlib.sha256(raw.encode()).hexdigest() and b['tick']==b['state']['tick']
                if seq:assert b['tick']==t+b['request']['dt_ns'] and b['receipt']['cfl']<=.4
                t=b['tick'];prior=h;n+=1
            assert [n-1,0,t,prior]==r['head'] and n==r['receipt_audits']+1
            assert F(*(int(x,16) for x in b['state']['solid_out']))*10**12==int(r['export_ng']) and b['state']['carbon_out']==r['carbon_export_ng']
        assert sha(db)==r['db_sha256'];checks[name]={'rows':n,'head':r['head'],'sha256':r['db_sha256'],'bytes':r['db_bytes'],'integrity':'ok','foreign_key_violations':0}
    with closing(ro(p/'f1.sqlite')) as a,closing(ro(p/'f1_resume.sqlite')) as b:
        sql='select seq,hash,body from epoch_events';assert all(x==y for x,y in zip_longest(a.execute(sql+' order by seq'),b.execute(sql+' where seq<=112 order by seq')))
    return {'scope':'structural check; not physical replay','runs':checks,'prefix_rows_exact':113,'rows_including_genesis':sum(x['rows'] for x in checks.values())}
if __name__=='__main__':
    assert __debug__
    print(json.dumps(check(Path(sys.argv[1])),indent=2,sort_keys=True))
