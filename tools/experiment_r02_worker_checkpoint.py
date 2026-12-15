"""R02-12 actual local-process transaction and interruption screen."""
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from dataclasses import replace
from fractions import Fraction as F
import json,multiprocessing as mp,os,tempfile,math
from pathlib import Path
from src.r02_independent_support import Patch,stitch
from src.r02_joint_checkpoint import Journal,context,wire
from src.r02_regional_workers import propose
from src.e018_subcycle import extensive,subcycle_bed
from src.mixed_exchange_candidate import geometry_from_cells
from src.m0 import canonical

DT=250000
STEPS=2


def cases():
    for axis in (0,1):
        for a,b in ((500,500),(500,250),(300,200)):
            span=math.lcm(a,b)*2
            if axis==0:
                A=Patch('A',span//a,2,a,(0,0),frozenset({(0,1)}))
                B=Patch('B',span//b,2,b,(4*a,0),frozenset({(0,0)}))
            else:
                A=Patch('A',2,span//a,a,(0,0),frozenset({(1,0)}))
                B=Patch('B',2,span//b,b,(0,-4*a),frozenset({(0,0)}))
            m=geometry_from_cells(stitch(A,B)[0])
            bed=tuple(F(i%4,128) for i in range(len(m.keys)))
            c=context(A,B,bed,12)
            for dry in (False,True):
                u=tuple((0.,0.,0.) if dry and k.startswith('B:') else (float(F(1,4)-z),.012,0.) for k,z in zip(m.keys,bed))
                x=extensive(m,u,tuple(F(h)*F(a)*2 for (h,_,_),a in zip(u,m.areas)))
                yield axis,a,b,dry,c,x


def die():
    os._exit(86)


def wrong_phase(fn,*args):
    token,owner,rows,pid=fn(*args)
    return token[:-1]+('wrong-phase',),owner,rows,pid


class Fault:
    def __init__(self,pool,phase,kill):
        self.pool,self.phase,self.kill=pool,phase,kill

    def submit(self,fn,*args):
        if args[0][-1]==self.phase:
            return self.pool.submit(die) if self.kill else self.pool.submit(wrong_phase,fn,*args)
        return self.pool.submit(fn,*args)


def crash_commit(path,c,x,p,mode):
    j=Journal(path,c,x)
    j.commit(p.expected,p.dt_ns,p.steps,proposal=p,preverify=True,crash=mode)
    os._exit(99)


def reject(fn,exc):
    try:fn()
    except exc:return
    raise AssertionError('unexpected acceptance')


def science():
    ctx=mp.get_context('spawn');counts={'cases':0,'windows':0,'steps':0,'seam_receipts':0,'rejects':0,'worker_exits':0,'crash_before':0,'crash_after':0,'cas_races':0};heads=[]
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(1,mp_context=ctx) as wA,ProcessPoolExecutor(1,mp_context=ctx) as wB:
        workers={'A':wA,'B':wB}
        for axis,a,b,dry,c,x in cases():
            path=Path(tmp)/f'{axis}-{a}-{b}-{dry}.db';j=Journal(path,c,x);head=j.head()
            for window in range(2):
                p,pids=propose(j,head[0],DT,STEPS,workers=workers);assert len(pids)==2 and os.getpid() not in pids
                if counts['cases']==0 and window==0:
                    for bad in (replace(p,state='[]'),replace(p,receipts='[]'),replace(p,dt_ns=DT+1),replace(p,expected=p.expected[:-1]+('wrong',))):
                        for pre in (False,True):
                            reject(lambda:j.commit(head[0],DT,STEPS,proposal=bad,preverify=pre),ValueError);assert j.head()==head;counts['rejects']+=1
                    for phase in ('flux','apply'):
                        with ProcessPoolExecutor(1,mp_context=ctx) as victim:
                            reject(lambda:propose(j,head[0],DT,STEPS,workers={'A':Fault(victim,phase,True),'B':wB}),BrokenProcessPool)
                            assert j.head()==head;counts['worker_exits']+=1
                        reject(lambda:propose(j,head[0],DT,STEPS,workers={'A':Fault(wA,phase,False),'B':wB}),ValueError)
                        assert j.head()==head;counts['rejects']+=1
                    child=ctx.Process(target=crash_commit,args=(path,c,x,p,'before'));child.start();child.join(20);assert child.exitcode==81
                    j.close();j=Journal(path,c,x);assert j.head()==head;counts['crash_before']+=1
                if counts['cases']==0 and window==1:
                    child=ctx.Process(target=crash_commit,args=(path,c,x,p,'after'));child.start();child.join(20);assert child.exitcode==82
                    j.close();j=Journal(path,c,x);assert j.head()[0][2:4]==(2,4*DT);counts['crash_after']+=1
                else:
                    committed=j.commit(head[0],DT,STEPS,proposal=p,preverify=bool(window));assert committed==j.head()
                head=j.head();reject(lambda:j.commit(p.expected,DT,STEPS,proposal=p,preverify=True),ValueError);assert j.head()==head;counts['rejects']+=1
                counts['windows']+=1;counts['steps']+=STEPS;counts['seam_receipts']+=STEPS*len(c.seams)
            n,token,y=j.verify();ref,logs=subcycle_bed(c.mesh,x,F(DT,10**9),4,c.bed,ratio=1)
            assert n==3 and token==head[0] and y==ref==head[1]
            rows=[json.loads(r[0]) for r in j.db.execute('SELECT body FROM joint WHERE seq>0 ORDER BY seq')]
            assert [v for body in rows for v in body['receipts']]==wire(logs)
            heads.append(head[0][-1]);counts['cases']+=1;j.close()
        # Deterministic interleaving: writer B commits after A's verification but before A obtains write lock.
        *_,c,x=next(cases());path=Path(tmp)/'race.db';a=Journal(path,c,x);b=Journal(path,c,x);head=a.head();p,_=propose(a,head[0],DT,STEPS,workers=workers)
        orig=a._verified_body
        def interleave(*args):
            body=orig(*args);b.commit(head[0],DT,STEPS,proposal=p);return body
        a._verified_body=interleave
        reject(lambda:a.commit(head[0],DT,STEPS,proposal=p,preverify=True),ValueError)
        assert a.verify()[0]==2 and a.head()==b.head();counts['cas_races']+=1;a.close();b.close()
    return {'counts':counts,'head_pins':heads,'scope':'trusted local fixed-bed synchronous proposals; no distributed authority'}


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
