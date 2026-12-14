import json,os,tempfile,multiprocessing as mp
from pathlib import Path
from fractions import Fraction as F
from src.m0 import canonical,digest
from src.r02_joint_checkpoint import context,Journal,wire
from src.r02_independent_support import stitch
from src.mixed_exchange_candidate import geometry_from_cells
from src.e018_subcycle import extensive,subcycle_bed
from tools.experiment_r02_independent_support import fixtures


def scenarios():
    for i,(axis,a,b) in enumerate(fixtures()):
        if i%2:continue
        m=geometry_from_cells(stitch(a,b)[0])
        for kind in ('moving','dry'):
            z=tuple(F(0) if kind=='dry' else F(i%4,128) for i in range(len(m.keys)))
            c=context(a,b,z,7)
            u=tuple((float(F(0) if kind=='dry' and k.startswith('B:') else F(1,4)-v),.012 if kind=='moving' else 0.,0.) for k,v in zip(m.keys,z))
            x=extensive(m,u,tuple(F(w[0])*F(a)*2 for w,a in zip(u,m.areas)))
            yield axis,a,b,kind,c,x


def worker(path,c,x,expected,mode,event=None):
    try:
        j=Journal(path,c,x)
        if event is not None:event.wait(10)
        j.commit(expected,250000,2,crash=mode);j.close()
    except ValueError as e:
        os._exit(83 if str(e)=='stale topology/epoch/clock/head' else 99)
    except BaseException:os._exit(99)
    os._exit(0)


def crash(path,c,x,expected,mode):
    p=mp.get_context('spawn').Process(target=worker,args=(path,c,x,expected,mode));p.start();p.join(15)
    if p.is_alive():p.kill();p.join();raise AssertionError('child timeout')
    assert p.exitcode=={'before':81,'after':82}[mode]


def race(path,c,x):
    j=Journal(path,c,x);expected=j.head()[0];j.close()
    ctx=mp.get_context('spawn');event=ctx.Event()
    ps=[ctx.Process(target=worker,args=(path,c,x,expected,None,event)) for _ in range(2)]
    for p in ps:p.start()
    event.set()
    for p in ps:
        p.join(15)
        if p.is_alive():p.kill();p.join();raise AssertionError('race timeout')
    codes=sorted(p.exitcode for p in ps);assert codes==[0,83]
    j=Journal(path,c,x);count,token,stock=j.verify();j.close()
    assert count==2 and token[3]==500000 and stock==subcycle_bed(c.mesh,x,F(1,4000),2,c.bed,ratio=1)[0]
    return codes


def rejected(f):
    try:f()
    except ValueError:return 1
    raise AssertionError('unexpected acceptance')


def science():
    rows=[];rejects=0
    with tempfile.TemporaryDirectory() as tmp:
        for n,(axis,a,b,kind,c,x) in enumerate(scenarios()):
            path=Path(tmp)/f'{n}.db';j=Journal(path,c,x);initial=j.head();j.close()
            crash(path,c,x,initial[0],'before');j=Journal(path,c,x);assert j.head()==initial and j.verify()==(1,*initial)
            middle=j.commit(initial[0],250000,2);j.close()
            crash(path,c,x,middle[0],'after');j=Journal(path,c,x);count,token,stock=j.verify();assert count==3 and token[3]==1000000
            ref,log=subcycle_bed(c.mesh,x,F(1,4000),4,c.bed,ratio=1);assert stock==ref
            bodies=[json.loads(r[0]) for r in j.db.execute('SELECT body FROM joint WHERE seq>0 ORDER BY seq')];assert [r for d in bodies for r in d['receipts']]==wire(log)
            assert j.head()==(token,stock)
            rejects+=rejected(lambda:j.commit(middle[0],250000,2));rejects+=rejected(lambda:j.commit(initial[0],250000,2))
            rows.append(dict(axis=axis,sides=[a.side,b.side],kind=kind,cells=len(x),seam_rows=sum(len(d['seams']) for d in bodies),head=token[-1],before_exit=81,after_exit=82))
            if n==0:
                rejects+=rejected(lambda:j.commit(token,0,2));rejects+=rejected(lambda:j.commit(token,250000,0));rejects+=rejected(lambda:j.commit(token[:1]+(8,)+token[2:],250000,2))
                rejects+=rejected(lambda:Journal(path,context(a,b,c.bed,8),x))
                # Even if locally rehashed, altered receipt must fail full replay.
                body=bodies[-1];body['seams'][0][-1][3]=['0x1','0x1'];j.db.execute('UPDATE joint SET pin=?,body=? WHERE seq=2',(digest(body),canonical(body)));rejects+=rejected(j.verify)
            j.close()
        _,_,_,_,c,x=next(scenarios());codes=race(Path(tmp)/'race.db',c,x)
    return dict(competing_writer_codes=codes,scope='local fixed-bed joint journal, process-exit recovery',cases=rows,trajectories=len(rows),committed_steps=len(rows)*4,before_commit_exits=len(rows),after_commit_exits=len(rows),rejections=rejects,formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
