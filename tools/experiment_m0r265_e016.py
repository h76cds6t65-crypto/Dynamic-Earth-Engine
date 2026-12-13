"""Native schema19 camera A/B plus display-only demand benchmark."""
import json,sys,tempfile,time,statistics
from pathlib import Path
from src import m0_v19 as rt,globe_local_candidate as geo
from src.m0 import digest,Rejected
from src.e015_selection import Picker
from src.e016_camera_observer import Observer
from tools.experiment_m0r251_e047 import sequence,check,raw
from tools.experiment_m0r79_global_local import SOURCE

FRAME=geo.frame('civil-dateline',.00001,179.99999)
MOVING={0:('globe',),1:('plane','globe'),4:('globe','plane','globe'),8:('plane',),11:('plane','globe')}

def path(mode,v):
    if mode=='fixed':return ('globe',)
    return MOVING.get(v,()) if mode in ('moving','demand') else ()

def exercise(root,mode,drop=False):
    file=Path(root)/'world.db';w=rt.World(file);obs=None;events=[];views=[];states=[];rejections=0;residuals=0
    try:
        initial=w.snapshot()
        if mode!='none':obs=Observer(SOURCE.read_bytes(),initial,w.identity,FRAME,demand_only=mode=='demand')
        def boundary(s):
            nonlocal rejections
            states.append(s);before=raw(w);v=s['version'];queries=path(mode,v)
            if obs:
                got=obs.capture(s,queries);views.extend(got)
                if queries:
                    pin,cat=obs.publisher.read();assert pin==obs.pin
                    view=obs.publisher.view(FRAME['patch']);saved=digest(view);view['patch']['cells'].clear();assert digest(obs.publisher.view(FRAME['patch']))==saved
                    for fn in (lambda:obs.publisher.view('unknown'),lambda:Picker(obs.publisher,'wrong-pin')):
                        try:fn()
                        except Rejected:rejections+=1
                        else:raise AssertionError('bad view accepted')
            assert raw(w)==before
            return dict(version=v,tick=s['tick'],state=digest(s),tables={k:digest(x) for k,x in before.items()})
        boundaries=[boundary(initial)]
        seq=sequence()[:-1] if drop else sequence()
        for i,(actor,op,args) in enumerate(seq):
            before=w.snapshot();p=rt.command('e016-'+str(i),i,op,**args);rec=w.execute(actor,p,1);s=w.snapshot()
            assert rec['state_hash']==digest(s);residuals+=len(check(before,s,op,args,rec)['residual'])
            prior=raw(w);assert w.execute(actor,p,1)==rec and raw(w)==prior
            events.append(rec);boundaries.append(boundary(s))
        cp=w.checkpoint();final=raw(w);assert w.verify()==s
        if not drop:
            assert s['trade']['contracts']['e047']['status']=='DELIVERED'
            assert sum(v['consumed_g'] for v in s['civil']['villages'].values())>0
            assert s['natural']['irrigation_out_ng']>0
    finally:w.close()
    w=rt.World(file)
    try:assert raw(w)==final and w.checkpoint()==cp
    finally:w.close()
    dest=Path(root)/'copy.db';rt.recover_copy(file,dest);w=rt.World(dest)
    try:assert raw(w)==final
    finally:w.close()
    return dict(authority=dict(boundaries=boundaries,receipts=events,checkpoint=cp,final={k:digest(x) for k,x in final.items()}),views=views,publications=obs.publications if obs else 0,rejections=rejections,residuals=residuals),states

def science():
    rows={}
    for mode in ('none','fixed','moving','demand'):
        with tempfile.TemporaryDirectory() as d:rows[mode],_=exercise(d,mode)
    assert all(r['authority']==rows['none']['authority'] for r in rows.values())
    assert rows['moving']['views']==rows['demand']['views']
    assert rows['moving']['publications']==12 and rows['demand']['publications']==5
    with tempfile.TemporaryDirectory() as d:negative,_=exercise(d,'none',True)
    assert negative['authority']['final']!=rows['none']['authority']['final']
    return dict(modes={k:dict(views=len(v['views']),publications=v['publications'],rejections=v['rejections'],residuals=v['residuals'],authority_hash=digest(v['authority'])) for k,v in rows.items()},commits=sum(len(v['authority']['receipts']) for v in rows.values()),exact_retries=sum(len(v['authority']['receipts']) for v in rows.values()),authority_boundaries=sum(len(v['authority']['boundaries']) for v in rows.values()),negative_control_different=True,reference=rows['none']['authority'],moving_view_hash=digest(rows['moving']['views']))

def benchmark():
    with tempfile.TemporaryDirectory() as d:_,states=exercise(d,'none')
    source=SOURCE.read_bytes()
    def run(lazy):
        ob=Observer(source,states[0],rt.identity('civil'),FRAME,demand_only=lazy)
        return tuple(v for s in states for v in ob.capture(s,path('moving',s['version'])))
    assert run(False)==run(True)
    pairs=[]
    for i in range(5):
        times={};outputs={}
        for lazy in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();outputs[lazy]=run(lazy);times[lazy]=time.perf_counter_ns()-t
        assert outputs[False]==outputs[True];pairs.append([times[False],times[True]])
    return dict(queries=len(outputs[True]),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),memory='NOT_RUN')
if __name__=='__main__':print(json.dumps(benchmark() if '--bench' in sys.argv else science(),sort_keys=True))
