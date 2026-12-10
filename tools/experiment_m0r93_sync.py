"""Prescribed synchronized transitions with actual T03 evolved states."""
import json
from fractions import Fraction as F
from pathlib import Path
from src.mixed_sync_candidate import Bridge
from src.mixed_exchange_candidate import geometry

MASKS=tuple(map(frozenset,({(1,1),(1,2)},{(1,1),(1,2)},{(1,2),(2,2)},set(),{(1,1)})))
def initial(kind,side):
    m=geometry(4,4,side,set())
    u=[]
    for k in m.keys:
        r,c=map(int,k[1:].split('c'))
        if kind=='rest':v=(.1,0.,0.)
        elif kind=='dry':v=(0.,0.,0.)
        elif kind=='dam':v=(.2 if c<2 else 0.,0.,0.)
        else:v=(.12+.015*((r+c)%3),.012*(c-1.5),.007*(r-1.5))
        u.append(v)
    return tuple(u)

def trace(kind,side,cached):
    b=Bridge(4,4,side,cached=cached);s=b.start(frozenset(),initial(kind,side));orig=s
    records=[];wall=[F(0)]*3;step_max=[F(0)]*3;remap_max=[F(0)]*3;denials=0
    def step():
        nonlocal s
        s,r=b.step(s)
        for i in range(3):wall[i]+=r['wall'][i];step_max[i]=max(step_max[i],abs(r['residual'][i]))
        assert r['cfl']<=.4 and max(map(abs,r['residual']))<=F(1,10**8)
        records.append(dict(kind='step',tick=s.tick,time=s.time,mask=sorted(s.mask),u=s.u,history=s.history,**r))
    for target in MASKS:
        step();step();before=s
        if kind=='pulse' and s.mask-target:
            try:b.transition(s,target,F(0),expected_tick=s.tick,expected_history=s.history)
            except ValueError as e:
                assert str(e)=='energy budget';denials+=1;assert s==before
            else:raise AssertionError('heterogeneous zero budget accepted')
        s,r=b.transition(s,target,F(1000),expected_tick=s.tick,expected_history=s.history)
        assert s.tick==before.tick and s.time==before.time
        for i in range(3):remap_max[i]=max(remap_max[i],abs(r['float_residual'][i]))
        for x in r['receipts']:
            assert x['before_stock_ng']==x['after_stock_ng'] and abs(x['aggregate_debt_ng'])<=F(1,2) and x['max_debt_ng']<1
        records.append(dict(kind='remap',tick=s.tick,time=s.time,mask=sorted(s.mask),u=s.u,history=s.history,**r))
    step();step()
    a=b.totals(orig.u,b.geom(orig.mask)[1]);z=b.totals(s.u,b.geom(s.mask)[1]);res=tuple(y-x+w for x,y,w in zip(a,z,wall));assert max(map(abs,res))<=F(1,10**8)
    if kind=='dry':assert all(v==(0.,0.,0.) for v in s.u)
    if kind=='rest':assert max(abs(x-y) for v in s.u for x,y in zip(v,(.1,0.,0.)))<=1e-13
    return dict(kind=kind,side_mm=side,steps=s.tick,transitions=len(MASKS),denials=denials,step_max=step_max,remap_max=remap_max,global_residual=res,records=records),b.builds

def encode(x):
    if isinstance(x,F):return f'{x.numerator}/{x.denominator}'
    raise TypeError(type(x))

def experiment():
    cases=[];builds=[]
    for side in (500,501):
        for kind in ('rest','pulse','dam','dry'):
            a,n=trace(kind,side,True);b,m=trace(kind,side,False);assert a==b
            cases.append(a);builds.append(dict(kind=kind,side_mm=side,cached=n,rebuild=m))
    return dict(screen='PASS_BOUNDED_SYNCHRONOUS_FLAT_REMAP',cases=cases,geometry_builds=builds,activation='NOT_ACTIVATED')
if __name__=='__main__':
    Path('evidence/M0R93-sync.json').write_text(json.dumps(experiment(),default=encode,sort_keys=True,separators=(',',':'))+'\n')
