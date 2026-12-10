import json,random
from dataclasses import replace
from fractions import Fraction as F
from src.mixed_remap_candidate import *

def variance(ch,p):
    M=p.water.exact/F(10**12); k=F(0); g=F(0)
    for c in ch:
        m=c.water.exact/F(10**12)
        if m:k+=((c.px-m*p.px/M)**2+(c.py-m*p.py/M)**2)/(2*m)
        g+=F(981,200000)*(m-c.area*M/p.area)**2/c.area
    return k,g

def run():
    rng=random.Random(9105); budget=F(10**10); cases=[]; compare=0
    for i in range(100):
        side=(250,500,501,1000)[i%4]; a,_=geometry(side); mass=Stock(rng.randrange(1,10**14), F(rng.randrange(-6,7),7)); m=mass.exact/F(10**12)
        p=State('r2c3',a,i,'snapshot-'+str(i),mass,Stock(rng.randrange(1,1000),F(1,3)),Stock(rng.randrange(1,10**8),F(-1,5)),m*F(rng.randrange(-10,11),10),m*F(rng.randrange(-10,11),10))
        w=[rng.randrange(0,10) for _ in range(4)];w=w if sum(w) else [1]*4;w=tuple(F(n,sum(w)) for n in w)
        if i%2==0:w=(F(1,4),)*4
        ch,r=split(p,side,budget,w); assert (ch,r)==split(p,side,budget,w,fast=False);compare+=1
        assert merge(ch,side,budget)[0]==p
        changed=tuple(replace(c,px=c.water.exact/F(10**12)*F(rng.randrange(-10,11),10),py=c.water.exact/F(10**12)*F(rng.randrange(-10,11),10)) for c in ch)
        q,z=merge(changed,side,budget);k,g=variance(changed,q);assert (k,g)==(-z['kinetic_delta_J'],-z['potential_delta_J'])
        cases.append(dict(i=i,side_mm=side,weights=w,water_ng=mass.ng,debt=mass.debt,split_delta_J=r['total_delta_J'],merge_kinetic_loss_J=k,merge_potential_loss_J=g,integer_water_residual=sum(c.water.ng for c in ch)-p.water.ng,exact_water_residual=sum(c.water.exact for c in ch)-p.water.exact,momentum_residual=(sum(c.px for c in changed)-q.px,sum(c.py for c in changed)-q.py)))
    shortcut=0
    for n in range(256):
        for d in (F(0),F(1,7),F(-1,7)):
            if n+d<0:continue
            s=Stock(n,d);w=(F(1,4),)*4;assert partition(s,w)==partition(s,w,fast=False);shortcut+=1
    return dict(status='PASS_BOUNDED_NOT_ACTIVATED',seed=9105,cases=cases,random_split=100,random_heterogeneous_merge=100,roundtrip_exact=100,variance_exact=100,shortcut_equal=shortcut,full_split_compare=compare,uniform_alloc_sort_calls_generic=shortcut,uniform_alloc_sort_calls_fast=0,max_kinetic_loss_J=max(c['merge_kinetic_loss_J'] for c in cases),max_potential_loss_J=max(c['merge_potential_loss_J'] for c in cases),formal_performance='NOT_RUN')
if __name__=='__main__': print(json.dumps(run(),sort_keys=True,default=str,indent=2))
