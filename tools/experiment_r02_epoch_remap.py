"""Local actual Journal before/after fan8 transition; no persistent epoch authority."""
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import tempfile,json,math,hashlib
from src.r02_independent_support import Patch,stitch
from src.r02_joint_checkpoint import Journal,context
from src.r02_epoch_remap import transition
from src.mixed_exchange_candidate import geometry_from_cells
from src.e018_subcycle import extensive
from src.m0 import digest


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
            new=(replace(A,mask=frozenset({(0,0)})),replace(B,mask=frozenset({(0,1)})))
            m=geometry_from_cells(stitch(A,B)[0]);c=context(A,B,(F(0),)*len(m.keys),0)
            for dry in (False,True):
                u=tuple((0.,0.,0.) if dry and k.startswith('B:') else (.25,.012,0.) for k in m.keys)
                x=extensive(m,u,tuple(F(h)*F(s)*2 for (h,_,_),s in zip(u,m.areas)))
                yield (A,B),new,c,x


def science():
    records=[]; rejects=0; controls=0
    with tempfile.TemporaryDirectory() as tmp:
        for i,(old,new,c,x) in enumerate(fixtures()):
            j=Journal(Path(tmp)/f'{i}.db',c,x)
            head,_=j.commit(j.head()[0],250000,1)
            source_sha=hashlib.sha256(Path(tmp,f'{i}.db').read_bytes()).hexdigest()
            n,y,r=transition(old,new,j,head,F(100))
            assert (n,y,r)==transition(old,new,j,head,F(100),indexed=False)
            assert n.epoch==1 and n.identity!=c.identity and n.seams!=c.seams
            assert j.verify()[1]==head
            assert hashlib.sha256(Path(tmp,f'{i}.db').read_bytes()).hexdigest()==source_sha
            k=Journal(Path(tmp)/f'{i}-next.db',n,y)
            next_head,_=k.commit(k.head()[0],250000,1)
            assert k.verify()[1]==next_head and r[4]+next_head[3]==500000
            for args in ((old,new,j,head[:-1]+('wrong',),F(100)),(old,old,j,head,F(100)),(old,new,j,head[:2]+(float(head[2]),)+head[3:],F(100))):
                try:transition(*args)
                except ValueError:rejects+=1
                else:raise AssertionError('unexpected acceptance')
            if r[6]!=['0x0','0x1']:
                try:transition(old,new,j,head,F(0))
                except ValueError:rejects+=1
                else:raise AssertionError('energy budget accepted')
            records.append(dict(old_cells=len(x),new_cells=len(y),old_seams=len(c.seams),new_seams=len(n.seams),bridge=digest(r),loss=r[6]))
            k.close();j.close()
            # At genesis, uniform per-patch state round trips with zero energy loss.
            j=Journal(Path(tmp)/f'{i}-zero.db',c,x)
            n,y,r=transition(old,new,j,j.head()[0],F(0))
            k=Journal(Path(tmp)/f'{i}-zero-next.db',n,y)
            back,z,rr=transition(new,old,k,k.head()[0],F(0))
            assert z==x and back.epoch==2 and r[6]==rr[6]==['0x0','0x1']
            k.close();j.close();controls+=1
        old,new,c,x=next(fixtures())
        bed=tuple(F(i,1000) for i in range(len(x)))
        bad=context(*old,bed,0);j=Journal(Path(tmp)/'heterogeneous.db',bad,x)
        try:transition(old,new,j,j.head()[0],F(100))
        except ValueError as e:assert 'heterogeneous bed' in str(e);rejects+=1
        else:raise AssertionError('heterogeneous bed accepted')
        j.close()
    return dict(cases=records,rejections=rejects,zero_loss_roundtrips=controls,physical_steps=2*len(records),scope='fixed flat bed; epoch-relative successor Journal; no durable cross-epoch chain')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
