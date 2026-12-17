"""Restore an exact I66 continuation from the verified I65 coarse parent; no evolution."""
import argparse, hashlib, json, os, sqlite3, tempfile
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
from m1_coast_page_delta import unpack
PARENT='eb6df41d9f5da52a09ff4b50125f74c383527d98305d037075b51841d3a3ee90'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def verify(parent,out,result):
    need(sha(parent)==PARENT and sha(out)==result['db_sha256'] and out.stat().st_size==result['db_bytes'],'DB bytes')
    need(result['parent_sha256']==PARENT and result['prefix_rows_exact']==129 and result['parent_head'][0]==128,'parent metadata')
    with closing(ro(parent)) as a,closing(ro(out)) as b:
        need(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'DB integrity')
        query='SELECT seq,hash,body FROM epoch_events'
        need(all(x==y for x,y in zip_longest(a.execute(query+' ORDER BY seq'),b.execute(query+' WHERE seq<=128 ORDER BY seq'))),'prefix rows')
        count=0;prev=None;tick=0
        for seq,h,raw in b.execute(query+' ORDER BY seq'):
            v=json.loads(raw);need(seq==count==v['seq'] and v['prior']==prev and hashlib.sha256(raw.encode()).hexdigest()==h and v['tick']==v['state']['tick'],'event chain')
            if seq:need(v['tick']==tick+v['request']['dt_ns'] and v['receipt']['cfl']<=.4,'clock/CFL')
            count+=1;prev=h;tick=v['tick']
        need([count-1,0,tick,prev]==result['head'] and count==result['receipt_audits']+1,'head/receipt count')
    need(sha(parent)==PARENT and sha(out)==result['db_sha256'],'unchanged')
    return dict(head=result['head'],db_sha256=sha(out),db_bytes=out.stat().st_size,prefix_rows_exact=129,rows=count,scope='byte and structural restoration, not physical replay')
def restore(parent,patch,meta,result,out):
    need(not out.exists() and out.parent.is_dir(),'fresh destination');p=json.loads(meta.read_text());r=json.loads(result.read_text());need(sha(parent)==PARENT and p['base_sha256']==PARENT and p['target_sha256']==r['db_sha256'],'pins')
    raw=unpack(parent.read_bytes(),patch.read_bytes(),p)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/'candidate.sqlite';stage.write_bytes(raw);del raw
        evidence=verify(parent,stage,r);need(not out.exists(),'destination collision');os.link(stage,out)
    return evidence
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('parent','patch','meta','result','out'):p.add_argument(k,type=Path)
    a=p.parse_args();print(json.dumps(restore(a.parent,a.patch,a.meta,a.result,a.out),sort_keys=True,indent=2))
