"""I64 short interface checks, not the one-second experiment."""
import argparse,json,sys,tempfile,time,copy
from pathlib import Path
from fractions import Fraction as F
from run_common import preflight,source,mask,load_audit,sha,need
from prepare_uniform import build
from verify_fields import compare,histogram,FIELDS

def test_histogram(result):
    r=json.loads(result.read_text());v=copy.deepcopy(r);v['new_dt_counts']={int(k):n for k,n in r['new_dt_counts'].items()}
    assert json.dumps(v['new_dt_counts'],sort_keys=True)!=json.dumps(r['new_dt_counts'],sort_keys=True)
    compare(v,r)
    bad=0
    for h in ({'0500000':26},{500000:26,'500000':26},{True:26},{0:1},{500000:False},{1000001:1},{500000:0},{500000:25,1000000:3}):
        z=dict(v,new_dt_counts=h)
        try:compare(z,r)
        except ValueError:bad+=1
        else:raise AssertionError('invalid histogram accepted')
    z=dict(v,db_sha256='bad')
    try:compare(z,r)
    except ValueError:bad+=1
    else:raise AssertionError('unrelated mismatch accepted')
    return bad

def run(a):
    preflight(a)
    from bounded import BoundedSurface,pin,fraction
    from src.r02_epoch_ledger import Ledger,token
    from session_ledger import SessionLedger
    audit,_=load_audit(a.overlay/'test_bounded.py')
    from src.g1_storage_candidate import Cell,invert,edge_depth
    # Existing G1 flat-cell closure. Native fixture only has constant cell elevations;
    # never fabricate shared corner samples at discontinuities.
    c=Cell((F(2),)*4,F(2),F(1,4));v=F(3,64);lo,hi,_=invert(c,v)
    assert lo==hi==F(11,4) and c.storage(lo)==v and edge_depth(lo,F(2),F(2),c.side)==F(3,16)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);generated=d/'uniform_generated.py';gsha=build(a.overlay/'bounded.py',generated);sys.path.insert(0,str(d));from uniform_generated import BoundedSurface as Control
        runs=[]
        for f in (1,2,4):
            s=source(a.inputs/f'f{f}.sqlite',f);m=Control(s,frozenset());need(len(m.keys)==25*f*f and sum(m.area)==25,'uniform support')
            orig=BoundedSurface(s,frozenset())
            try:orig(orig.initial,'advance',dict(opening=pin(orig.initial),dt_ns=1000000))
            except ValueError as e:need(str(e)=='mixed mesh required','unexpected rejection')
            else:raise AssertionError('old uniform should reject')
            # Mixed path unchanged except identity. One paired identical step.
            old=BoundedSurface(s,mask(f));new=Control(s,mask(f));x,r=old(old.initial,'advance',dict(opening=pin(old.initial),dt_ns=1000000));y,t=new(new.initial,'advance',dict(opening=pin(new.initial),dt_ns=1000000))
            strip=lambda z:{k:v for k,v in z.items() if k not in ('model','context')}
            assert strip(x)==strip(y) and r==t and x['context']!=y['context'];audit(old,old.initial,x,r);audit(new,new.initial,y,t)
            p=d/f'f{f}.sqlite';l=SessionLedger(p,m.initial,m);h=token(l.genesis());start=time.perf_counter();h=l.advance_many(h,3,1000000);sec=time.perf_counter()-start;l.close();before=sha(p)
            # Reopen with original ledger; exact canonical full replay of three new uniform events.
            z=Ledger(p,m.initial,m);last=z.verify(h);prev=m.initial;max_cfl=0;n=0
            for raw, in z.db.execute('select body from epoch_events where seq>0 order by seq'):
                b=json.loads(raw);audit(m,prev,b['state'],b['receipt']);max_cfl=max(max_cfl,b['receipt']['cfl']);prev=b['state'];n+=1
            assert n==3 and prev==last['state'] and h[2]==3000000 and max_cfl<=.4 and z.db.execute('pragma integrity_check').fetchone()==('ok',);z.close();assert sha(p)==before
            runs.append(dict(factor=f,cells=len(m.keys),events=n,head=h,db_sha256=before,export_ng=str(fraction(prev['solid_out'])*10**12),max_cfl=max_cfl,commit_seconds=sec,mixed_receipts_exact=True,old_uniform_rejected=True))
        return dict(scope='fresh 3ms uniform interface candidate; original I58 histories untouched; no original one-second gate or performance comparison',derived_sha256=gsha,invalid_histogram_or_other_mismatch_rejected=test_histogram(a.i63_result),g1_flat_exact=True,runs=runs)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','inputs','i63_result'):p.add_argument(k,type=Path)
    print(json.dumps(run(p.parse_args()),indent=2,sort_keys=True))
