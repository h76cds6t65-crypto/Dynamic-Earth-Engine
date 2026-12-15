"""Actual fixed-bed R02 kernel across two persisted mask changes."""
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,math,multiprocessing as mp,tempfile,os
from src.r02_epoch_ledger import Ledger,canonical,pin,token
from src.r02_independent_support import Patch,stitch
from src.r02_joint_checkpoint import context,wire,unstock
from src.r02_epoch_physics import PhysicalModel,initial,patch_wire
from src.mixed_exchange_candidate import geometry_from_cells
from src.e018_subcycle import extensive,subcycle_bed

DT=250000

def fixtures():
    for axis in (0,1):
        for a,b in ((500,500),(500,250),(300,200)):
            span=math.lcm(a,b)*2
            if axis==0:
                A=Patch('A',span//a,2,a,(0,0),frozenset({(0,1)}))
                B=Patch('B',span//b,2,b,(4*a,0),frozenset({(0,0)}))
            else:
                A=Patch('A',2,span//a,a,(0,0),frozenset({(1,0)}))
                B=Patch('B',2,span//b,b,(0,-4*a),frozenset({(0,0)}))
            dest=(replace(A,mask=frozenset({(0,0)})),replace(B,mask=frozenset({(0,1)})))
            m=geometry_from_cells(stitch(A,B)[0]);c=context(A,B,(F(0),)*len(m.keys),0)
            for dry in (False,True):
                u=tuple((0.,0.,0.) if dry and k.startswith('B:') else (.25,.012,0.) for k in m.keys)
                x=extensive(m,u,tuple(F(h)*F(s)*2 for (h,_,_),s in zip(u,m.areas)))
                yield (A,B),dest,c,x


def reject(fn):
    try:fn()
    except ValueError:return 1
    raise AssertionError('unexpected acceptance')


def request(body,kind,dest=None):
    opening=pin(body['state'])
    return dict(dt_ns=DT,opening=opening) if kind=='advance' else dict(patches=[patch_wire(p) for p in dest],budget=wire(F(100)),opening=opening)


def child(path,init,head,req,mode):
    l=Ledger(path,init,PhysicalModel());l.commit(head,'remap',req,crash=mode)


def science():
    counts=dict(cases=0,advances=0,remaps=0,rejections=0,crash_before=0,crash_after=0,forgeries=0,single_domain=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,(pair,dest,c,x) in enumerate(fixtures()):
            init=initial(pair,c,x);path=Path(tmp)/f'{i}.db';l=Ledger(path,init,PhysicalModel());head=token(l.genesis())
            opening_totals=tuple(map(sum,zip(*x)))
            for k,kind in enumerate(('advance','remap','advance','remap','advance')):
                old=l.verify(head);target=dest if k==1 else pair
                req=request(old,kind,target)
                if kind=='advance':
                    from src.r02_epoch_physics import patches,build
                    state=old['state'];cx=build(canonical([state['patches'],state['bed'],state['epoch']]))
                    ref,log=subcycle_bed(cx.mesh,unstock(state['stocks']),F(DT,10**9),1,cx.bed,ratio=1)
                if kind=='remap' and i==0:
                    mode='before' if k==1 else 'after'
                    expected=token(l.next(old,kind,req));p=mp.get_context('spawn').Process(target=child,args=(path,init,head,req,mode));p.start();p.join(15)
                    if p.is_alive():p.terminate();p.join();raise RuntimeError('crash timeout')
                    assert p.exitcode==(81 if mode=='before' else 82)
                    l.close();l=Ledger(path,init,PhysicalModel())
                    if mode=='before':
                        assert l.verify(head)==old;counts['crash_before']+=1
                        head=l.commit(head,kind,req)
                    else:
                        head=expected;assert l.verify(head)['state']['epoch']==2;counts['crash_after']+=1
                else:head=l.commit(head,kind,req)
                new=l.verify(head);s=new['state'];assert (new['epoch'],new['tick'])==(s['epoch'],s['tick'])
                totals=tuple(map(sum,zip(*unstock(s['stocks']))));assert totals[0]==opening_totals[0] and totals[3]==opening_totals[3]
                if kind=='advance':
                    assert unstock(s['stocks'])==ref and new['receipt']['physical']==wire(log);counts['single_domain']+=1;counts['advances']+=1
                else:
                    assert old['tick']==new['tick'] and old['epoch']+1==new['epoch']
                    assert totals==tuple(map(sum,zip(*unstock(old['state']['stocks']))));counts['remaps']+=1
                counts['rejections']+=reject(lambda:l.commit(head,kind,req)) # stale physical opening even with fresh ledger head
            assert head[1:3]==(2,3*DT)
            if i==0:
                original=l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()
                for type_only in (True,False):
                    prior=None
                    for seq,h,raw in original:
                        b=json.loads(raw)
                        if seq==1:b['receipt']['start']=0.0 if type_only else 1
                        b['prior']=prior;prior=pin(b)
                        l.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(prior,canonical(b),seq))
                    counts['forgeries']+=reject(lambda:l.verify(head[:-1]+(prior,)))
                    l.db.executemany('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',[(h,r,s) for s,h,r in original]);assert l.verify(head)
            l.close();l=Ledger(path,init,PhysicalModel(cached=True));assert l.verify(head);l.close()
            heads.append(head[-1]);counts['cases']+=1
    return dict(counts=counts,heads=heads,tick_ns=3*DT,scope='selective fixed-bed actual R02 physics; no worker proposals or dynamic-bed authority')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
