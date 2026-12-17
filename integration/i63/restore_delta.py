"""Restore I63 exact canonical event delta onto a new I62 copy; no physics shortcut.
Structural restore only unless the caller then runs adaptive_coast.verify.
"""
import argparse,hashlib,json,sqlite3,shutil,os,tempfile
from pathlib import Path
from contextlib import closing

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def need(ok,msg):
    if not ok:raise ValueError(msg)

def _restore(parent,delta,result,out):
    r=json.loads(result.read_text());need(not out.exists(),'destination exists');need(sha(parent)==r['parent_sha256'],'parent SHA')
    pseq,epoch,tick,prior=r['parent_head'];need(epoch==0,'parent epoch');schedule=r['schedule'];need(len(schedule)==r['new_receipt_audits'],'schedule count')
    shutil.copyfile(parent,out)
    with closing(sqlite3.connect(out,isolation_level=None)) as db:
        db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
        try:
            seq,h,raw=db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq DESC LIMIT 1').fetchone();b=json.loads(raw)
            need((seq,h,b['tick'])==(pseq,prior,tick) and hashlib.sha256(raw.encode()).hexdigest()==h,'parent head')
            with delta.open(encoding='utf-8') as f:
                for sc in schedule:
                    line=f.readline();need(bool(line),'delta truncated');row=json.loads(line);need(type(row) is list and len(row)==3,'row shape');seq,h,raw=row;b=json.loads(raw)
                    dt=b['request']['dt_ns'];need(seq==pseq+1==b['seq']==sc['seq'] and h==sc['head']==hashlib.sha256(raw.encode()).hexdigest() and raw==canonical(b) and b['prior']==prior and b['kind']=='advance' and b['epoch']==0 and type(dt) is int and 0<dt<=1000000 and b['tick']==tick+dt==b['state']['tick']==sc['closing_ns'] and sc['opening_ns']==tick and b['receipt']['cfl']<=.4,'delta chain or clock')
                    db.execute('INSERT INTO epoch_events VALUES(?,?,?)',(seq,h,raw));pseq,prior,tick=seq,h,b['tick']
                    # Match original committed batch boundaries.
                    if seq%16==0:db.commit();db.execute('BEGIN IMMEDIATE')
                need(not f.readline(),'extra delta row')
            need([pseq,0,tick,prior]==r['head'],'final head');db.commit()
            need(db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall(),'restored integrity')
        except BaseException:
            db.rollback();raise
    need(sha(parent)==r['parent_sha256'],'parent mutated');need(sha(out)==r['db_sha256'],'restored DB bytes mismatch');print(json.dumps(dict(status='STRUCTURAL_RESTORE_PASS',db_sha256=sha(out),bytes=out.stat().st_size,head=r['head'],physical_replay='NOT_RUN_BY_THIS_SCRIPT')))
def restore(parent,delta,result,out):
    need(not out.exists(),'destination exists')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged=Path(tmp)/'candidate.sqlite';_restore(parent,delta,result,staged)
        os.link(staged,out)  # exclusive publish only after exact-byte qualification

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','delta','result','out'):p.add_argument(name,type=Path)
    a=p.parse_args();restore(a.parent,a.delta,a.result,a.out)
