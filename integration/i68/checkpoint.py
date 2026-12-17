"""Pinned I65/I66 continuation checkpoint. Structural verification is not physical replay.
Use the unchanged I65 run_uniform.py --verify-head for full qualification.
"""
import argparse,hashlib,json,os,sqlite3,tempfile
from pathlib import Path
from itertools import zip_longest
from contextlib import closing
from fractions import Fraction as F
PARENTS={1:'33be7a90991e23acfd733c12da60508c39269610335c503cb858378606295271',2:'5d2577bac31ae01ca8f46c24a4e613a0a984ccd051fd2ad394b7ef813ded3c09',4:'2a48d40a99810c8623b23354b64989d07fe6eb1037ac40e750f4100cc0f4325f'}
PARENT_HEADS={1:576,2:112,4:112}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def inspect(parent,out,f):
    need(sha(parent)==PARENTS[f],'parent pin'); before=sha(out)
    need(not Path(str(out)+'-journal').exists() and not Path(str(out)+'-wal').exists(),'unsettled database')
    n0=PARENT_HEADS[f];q='SELECT seq,hash,body FROM epoch_events';hist={};maxc=0;export=F(0);carbon=0
    with closing(ro(parent)) as a,closing(ro(out)) as b:
        need(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'integrity')
        need(all(x==y for x,y in zip_longest(a.execute(q+' ORDER BY seq'),b.execute(q+' WHERE seq<=? ORDER BY seq',(n0,)))),'prefix changed')
        n=0;t=0;prev=None
        for seq,h,raw in b.execute(q+' ORDER BY seq'):
            v=json.loads(raw);need(seq==n==v['seq'] and v['prior']==prev and hashlib.sha256(raw.encode()).hexdigest()==h and v['tick']==v['state']['tick'],'chain')
            if seq:
                dt=v['request']['dt_ns'];c=v['receipt']['cfl'];need(type(dt) is int and 0<dt<=1000000 and v['tick']==t+dt and 0<=c<=.4,'clock/CFL');hist[str(dt)]=hist.get(str(dt),0)+1;maxc=max(maxc,c)
                for _,vals,tag in v['receipt']['reset']:
                    export+=F(*(int(x,16) for x in vals[2]))*10**12;carbon+=tag
            t=v['tick'];prev=h;n+=1
        need(n>n0+1 and t<=10**9,'no new history or overrun')
        need(export==F(*(int(x,16) for x in v['state']['solid_out']))*10**12 and carbon==v['state']['carbon_out'],'export receipt total')
    need(sha(out)==before and sha(parent)==PARENTS[f],'source changed')
    return dict(factor=f,head=[n-1,0,t,prev],tick_ns=t,target_ns=10**9,max_dt_ns=1000000,db_sha256=before,db_bytes=out.stat().st_size,parent_sha256=PARENTS[f],prefix_rows_exact=n0+1,new_events=n-1-n0,dt_counts=hist,max_cfl=maxc,export_ng=str(export),carbon_export_ng=carbon,sqlite_integrity='ok',foreign_key_violations=0,scope='structural chain and cumulative export; full physics replay separately required')
def restore(parent,patch,meta,expected,out):
    from m1_coast_page_delta import unpack
    need(not out.exists() and out.parent.is_dir(),'fresh destination')
    m=json.loads(meta.read_text());r=json.loads(expected.read_text());f=r['factor']
    need(m['base_sha256']==PARENTS[f] and m['target_sha256']==r['db_sha256'],'metadata pins')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        p=Path(tmp)/'candidate.sqlite';p.write_bytes(unpack(parent.read_bytes(),patch.read_bytes(),m));e=inspect(parent,p,f);need(e==r,'restored record mismatch');os.link(p,out)
    return e
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);q=s.add_parser('inspect');q.add_argument('parent',type=Path);q.add_argument('out',type=Path);q.add_argument('factor',type=int,choices=(1,2,4));q=s.add_parser('restore');
    for k in ('parent','patch','meta','expected','out'):q.add_argument(k,type=Path)
    a=p.parse_args(); print(json.dumps(inspect(a.parent,a.out,a.factor) if a.op=='inspect' else restore(a.parent,a.patch,a.meta,a.expected,a.out),sort_keys=True,indent=2))
