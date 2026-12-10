import json,random
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from src.mixed_policy_candidate import *
from src.mixed_remap_candidate import Stock,geometry

def wet(g=F(0),retreat=False):return Observation(F(1),F(1,10),g,F(0),F(0),retreat)
def dry():return Observation(F(0),F(0),F(0),F(0),F(0))
def partial():return Observation(F(1,2),F(0),F(0),F(0),F(0))
def enc(x):
    if isinstance(x,F):return str(x)
    raise TypeError(type(x))
def check(before,after):
    for k in before:
        a,b=before[k],after[k]
        for s in ['water','suspended','solid']:
            for v in ['ng','debt','exact']:assert sum(getattr(getattr(x,s),v) for x in a)==sum(getattr(getattr(x,s),v) for x in b)
        for s in ['area','px','py']:assert sum(getattr(x,s) for x in a)==sum(getattr(x,s) for x in b)
        assert {(x.tick,x.history) for x in a}=={(x.tick,x.history) for x in b}

def trace(reverse=False,reuse_geometry=True):
    rows,cols=5,7; domain=keys(rows,cols); p=initial(rows,cols); a=geometry(500)[0]
    data={k:(State(f'r{k[0]}c{k[1]}',a,0,'synthetic-payload',Stock(25*10**12),Stock(7),Stock(11),F(1),F(-2)),) for k in domain}
    result=[]
    fronts=[0,1,2,3,4,5,6,7,8,9,9,9,8,7,6,5,4,3,2,1]
    # Observations and remap payload are prescribed independently: not a hydrodynamic trajectory.
    for t,f in enumerate(fronts):
        data={k:tuple(replace(x,tick=t) for x in v) for k,v in data.items()}
        o={k:wet() if k[1]+(k[0]%2)<f else partial() if k[1]+(k[0]%2)==f else dry() for k in domain}
        predicted={k for k in domain if k[1]+(k[0]%2)==(f+1 if t<12 else f-1)}
        if t>=12:o={k:replace(v,retreat=True) if k[1]+(k[0]%2)==f else v for k,v in o.items()}
        # Camera sequence deliberately outside API, never used to alter inputs.
        camera=(t*11%35) if reverse else (t*3%35)
        if reverse:o=dict(reversed(list(o.items())));data=dict(reversed(list(data.items())))
        before=data;p,data,acts,rec,buf,visits=apply(rows,cols,p,t,o,predicted,before,500,reuse_geometry=reuse_geometry);check(before,data)
        result.append(dict(tick=t,front=f, dry_splits=[k for k,act,_ in acts if act=='split' and o[k].wet==0],buffer=sorted(buf),actions=acts,receipts=rec,fine=sum(m.fine for _,m in p.memory),quiet=[(k,m.quiet_ticks) for k,m in p.memory],visits=visits))
    return result

def main():
    rng=random.Random(9205); cases=[]
    for i in range(100):
        r,c=rng.randint(2,12),rng.randint(2,9);d=rng.randint(0,4);dom=keys(r,c);seeds=set(rng.sample(dom,rng.randint(0,len(dom))));out,visits=buffer(r,c,seeds,d);ref=set();comparisons=0
        for k in dom:
            for s in sorted(seeds):
                comparisons+=1
                if abs(k[0]-s[0])+abs(k[1]-s[1])<=d:ref.add(k)
        assert out==ref;cases.append(dict(rows=r,cols=c,radius=d,seeds=sorted(seeds),buffer=sorted(out),visits=visits,oracle_comparisons=comparisons))
    from unittest.mock import patch
    import src.mixed_policy_candidate as policy
    with patch.object(policy,"geometry",wraps=geometry) as counter:
        t=trace();cached=counter.call_count
    with patch.object(policy,"geometry",wraps=geometry) as counter:
        assert t==trace(reuse_geometry=False);direct=counter.call_count
    assert t==trace(True)
    assert any(x["dry_splits"] for x in t)
    assert (direct,cached)==(700,20)
    p=initial(1,9);timeline=[];o={k:wet() for k in keys(1,9)}
    for tick,s in enumerate([1,4,7,8,1]):
        p,acts,buf,_=decide(1,9,p,tick,o,{(0,s)});timeline.append(dict(tick=tick,seed=s,cell0=acts[0][1],buffer=sorted(buf),quiet=dict(p.memory)[(0,0)].quiet_ticks))
    assert [x['cell0'] for x in timeline]==['split','hold','hold','merge','split']
    counts={a:sum(x[1]==a for row in t for x in row['actions']) for a in ['hold','split','merge','deny']}
    assert counts['split']>0 and counts['merge']>0
    print(json.dumps(dict(buffer_cases=cases,buffer_visits=sum(x['visits'] for x in cases),oracle_comparisons=sum(x['oracle_comparisons'] for x in cases),timeline=timeline,trace=t,counts=counts,decision_order_camera_external_equal=True,geometry_validation_calls=dict(direct=direct,cached=cached,exact=True),dry_splits=sum(len(x["dry_splits"]) for x in t),synthetic_only=True),default=enc,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
