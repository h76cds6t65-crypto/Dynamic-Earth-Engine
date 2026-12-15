"""Storage-only fixtures from sealed M267 E018, not latest R02 physical admission."""
import json,os,tempfile,multiprocessing as mp
from functools import partial
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as F
from src.m0 import canonical,digest
from src.m0_v2 import connect,tx
from src.r02_archive_codec import encode,decode
from src.r02_journal_tiers import Mirror,chain
from src.mixed_exchange_candidate import geometry
from src.e018_subcycle import extensive,subcycle
from tools.experiment_m0r267_e018 import MASKS,init,audit

DT=250000


def wire(v):
    if type(v) is F:return [hex(v.numerator),hex(v.denominator)]
    if type(v) in (tuple,list):return [wire(x) for x in v]
    return v


def physical_rows(mask,kind,n):
    m=geometry(2,3,500,MASKS[mask]);u,s=init(m,kind);x=extensive(m,u,s)
    ctx=digest(['sealed-M267-flat-fixture',mask,kind,repr(m)])
    rows=[];prior=None
    def add(b):
        nonlocal prior
        prior=digest(b);rows.append((b['seq'],prior,canonical(b)))
    add(dict(context=ctx,epoch=0,seq=0,start=0,end=0,prior=None,state=wire(x),dt_ns=0,steps=0,receipts=[],seams=[]))
    if n:
        _,log=subcycle(m,u,s,F(DT,10**9),n,ratio=1);audit(m,log,1)
        for k,l in enumerate(log,1):
            add(dict(context=ctx,epoch=0,seq=k,start=(k-1)*DT,end=k*DT,prior=prior,state=wire(l[1]),dt_ns=DT,steps=1,receipts=wire((l,)),seams=[]))
    return tuple(rows)


def physics(mask,kind,rows):
    if rows!=physical_rows(mask,kind,len(rows)-1):raise ValueError('fixture physics mismatch')
    return chain(rows)


def crash(path,source,old,new,mask,kind,mode):
    m=Mirror(path);m.refresh(source,old,new,partial(physics,mask,kind),crash=mode);os._exit(99)


def rejected(fn):
    try:fn()
    except ValueError:return 1
    raise AssertionError('unexpected acceptance')


def science():
    cases=[];rejects=before=after=0
    with tempfile.TemporaryDirectory() as tmp:
        for mask in range(2):
            for kind in ('rest','moving','pulse'):
                source=physical_rows(mask,kind,12);verify=partial(physics,mask,kind)
                path=Path(tmp)/f'{mask}-{kind}.db';orig=path.with_suffix('.source');db=connect(orig)
                with tx(db):
                    db.execute('CREATE TABLE joint(seq INTEGER PRIMARY KEY,pin TEXT,body TEXT)')
                    db.executemany('INSERT INTO joint VALUES(?,?,?)',source)
                db.close();original=sha256(orig.read_bytes()).hexdigest();m=Mirror(path);sizes=[];old=None
                for n in (4,8,12):
                    db=connect(orig);snapshot=tuple(db.execute('SELECT seq,pin,body FROM joint WHERE seq<=? ORDER BY seq',(n,)));db.close();target=chain(snapshot)
                    if mask==0 and kind=='moving' and n==8:
                        m.close()
                        for mode,code in (('before',81),('after',82)):
                            p=mp.get_context('spawn').Process(target=crash,args=(path,snapshot,old,target,mask,kind,mode));p.start();p.join(20)
                            if p.is_alive():p.kill();p.join();raise AssertionError('child timeout')
                            assert p.exitcode==code
                            m=Mirror(path);assert m.verify(old if mode=='before' else target,verify)==(source[:5] if mode=='before' else snapshot);m.close()
                            before+=mode=='before';after+=mode=='after'
                        m=Mirror(path)
                    else:assert m.refresh(snapshot,old,target,verify)==target
                    m.close();m=Mirror(path)
                    assert m.verify(target,verify)==snapshot and all(m.lookup(k)==r for k,r in enumerate(snapshot))
                    h=m.db.execute('SELECT count(*) FROM hot').fetchone()[0];cold=m.db.execute('SELECT count(*) FROM cold').fetchone()[0]
                    assert h<=4 and cold==n//4 and h==1
                    sizes.append([n,h,cold,path.stat().st_size]);old=target
                if mask==0 and kind=='rest':
                    rejects+=rejected(lambda:Mirror(orig))
                    rejects+=rejected(lambda:m.refresh(source,None,old,verify))
                    rejects+=rejected(lambda:m.refresh(source,old,old,verify))
                    rejects+=rejected(lambda:m.verify(old[:-1]+('wrong',),verify))
                    rejects+=rejected(lambda:m.lookup(99))
                    segment=m.db.execute('SELECT lo,hi,n,pin,blob FROM cold WHERE lo=0').fetchone()
                    m.db.execute('DELETE FROM cold WHERE lo=0');rejects+=rejected(lambda:m.verify(old,verify));m.db.execute('INSERT INTO cold VALUES(?,?,?,?,?)',segment)
                    m.db.execute('UPDATE cold SET blob=? WHERE lo=0',(segment[-1][:-1],));rejects+=rejected(lambda:m.verify(old,verify));m.db.execute('UPDATE cold SET blob=? WHERE lo=0',(segment[-1],))
                    # Rehash a forged entire chain and use its new anchor: physics still rejects it.
                    forged=[];prior=None
                    for seq,_,raw in source:
                        body=json.loads(raw);body['prior']=prior
                        if seq==1:body['receipts'][0][2][0][2][3]=['0x1','0x1']
                        prior=digest(body);forged.append((seq,prior,canonical(body)))
                    bad=Mirror(path.with_suffix('.bad'));rejects+=rejected(lambda:bad.refresh(forged,None,chain(forged),verify));assert bad.head() is None;bad.close()
                    # Rehashed segment but unchanged external head fails chain/anchor.
                    modified=list(decode(segment));modified[1]=forged[1]
                    m.db.execute('UPDATE cold SET n=?,pin=?,blob=? WHERE lo=0',encode(modified));rejects+=rejected(lambda:m.verify(old,verify));m.db.execute('UPDATE cold SET n=?,pin=?,blob=? WHERE lo=0',segment[2:]);assert m.verify(old,verify)==source
                assert sha256(orig.read_bytes()).hexdigest()==original
                cases.append(dict(mask=mask,kind=kind,source_bytes=orig.stat().st_size,mirror_bytes=path.stat().st_size,rows=len(source),head=old[-1],growth=sizes));m.close()
    return dict(scope='sealed M267 flat-bed storage fixtures, no latest R02 integration',cases=cases,steps=72,rows=78,refreshes=18,restarts=18,before_exit=before,after_exit=after,rejections=rejects)

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
