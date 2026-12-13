import copy,json,pathlib,tempfile
from unittest.mock import patch
from src import e048_delay_candidate as e, m0_v19 as r, core_recovery_audit as a
from src.m0 import Rejected,digest
STRATEGIES=[{'water':'previous-step','grain':'previous-step'},{'water':'previous-step','grain':'same-step'},{'water':'same-step','grain':'previous-step'}]
def oracle(stock,s):
    w,g=stock['water']['B'],stock['grain']['B']
    if s['water']=='same-step': dg=1+(w//2)%7;dw=1+((g+dg)//2)%7
    elif s['grain']=='same-step': dw=1+(g//2)%7;dg=1+((w+dw)//2)%7
    else: dw=1+(g//2)%7;dg=1+(w//2)%7
    return {'water':{'A':stock['water']['A']-dw,'B':w+dw},'grain':{'A':stock['grain']['A']-dg,'B':g+dg}}
def reject(w,fn):
    before=a.snapshot(w)
    try: fn()
    except Rejected as err: reason=str(err)
    else: raise AssertionError('unexpected acceptance')
    assert a.snapshot(w)==before
    return reason

def fixture(root):
    worlds=[]
    for case,s in enumerate(STRATEGIES):
      pair=[]
      for reverse in (False,True):
        path=pathlib.Path(root)/f'{case}-{reverse}.db';h=e.Host(path);w=h._world;rejects=[];steps=[]
        try:
          for i in range(3):
            opening=w.snapshot(); key=f'feedback{i}'; strategy=dict(reversed(list(s.items()))) if reverse else dict(s)
            run=lambda st=strategy,op=opening,k=key,g=1:h.delayed_step(k,op,st,g)
            for bad in ({'water':'same-step','grain':'same-step'},{'water':'previous-step'},{'water':'iteration','grain':'previous-step'}): rejects.append(reject(w,lambda:run(st=bad)))
            forged=copy.deepcopy(opening);forged['stock']['water']['B']+=1
            rejects.append(reject(w,lambda:run(op=forged)));rejects.append(reject(w,lambda:run(g=2)))
            if i: rejects.append(reject(w,lambda:run(k='feedback0')))
            native_apply=r.apply
            def fail(*args,**kw):
                result=native_apply(*args,**kw);assert result[0]['version']==opening['version']+1;raise RuntimeError('injected after native apply')
            with patch.object(r,'apply',side_effect=fail):
                def raw():return tuple(tuple(w.db.execute(f'SELECT * FROM {t} ORDER BY 1')) for t in ('state19','journal19','outbox19','checkpoint19'))
                before=raw()
                try:run()
                except RuntimeError as err:assert str(err)=='injected after native apply'
                else:raise AssertionError('injection missing')
                assert raw()==before
            rejects.append('late stage rollback')
            rec=run();after=w.verify();expected=oracle(opening['stock'],s);assert after['stock']==expected
            assert all(sum(after['stock'][k].values())==sum(opening['stock'][k].values()) for k in e.KINDS)
            assert after['tick']==opening['tick']+e.STEP
            before=a.snapshot(w);assert run()==rec and a.snapshot(w)==before
            steps.append({'stock':expected,'receipt':digest(rec),'tick':after['tick']})
          w.checkpoint();fp=a.fingerprints(w);final=w.verify()
        finally:h.close()
        h=e.Host(path)
        try:
            assert a.fingerprints(h._world)==fp
            assert h.delayed_step(key,opening,strategy,1)==rec
            assert a.fingerprints(h._world)==fp
        finally:h.close()
        dst=pathlib.Path(root)/f'{case}-{reverse}-copy.db';assert r.recover_copy(path,dst)==final
        w=r.World(dst)
        try:assert a.fingerprints(w)==fp
        finally:w.close()
        pair.append(dict(steps=steps,rejects=rejects,fingerprints=fp))
      assert pair[0]==pair[1];worlds.extend(pair)
    return dict(worlds=worlds,world_count=len(worlds),commits=18,retries=18,reopened_retries=6,rejections=sum(len(w['rejects']) for w in worlds),late_rollbacks=18,formal='NOT_RUN')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:print(json.dumps(fixture(d),sort_keys=True,indent=2))
