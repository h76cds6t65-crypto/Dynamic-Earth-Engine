import json,tempfile
from pathlib import Path
from contextlib import closing
from fractions import Fraction as F
from src import m0_v19 as n,core_recovery_audit as audit
from src.m0 import digest
from src.spacetime import Z
from src.deep_frame_reference import Stamp,EPOCH
from src.e284_native_frame import bind,verify,compile_route,OFFSET


def reject(fn):
    try:fn()
    except ValueError:return 1
    raise AssertionError('expected rejection')


def check(w,b):
    g=b.graph;s=b.stamp;t=s.ns-OFFSET;checks=0
    # independent scalar analytical formulas; desk is translated in room coordinates.
    origin=(10**29,0,0)
    for p,v in ((Z,Z),((F(1,100),0,0),Z),((2,-3,5),(4,5,-6)),((F(-3,100),F(7,100),9),(1,2,3))):
        x,y,z=(p[0]+2,p[1]+3,p[2]+4);a,c,d=v
        rx=(3*x-4*y)/F(5);ry=(4*x+3*y)/F(5)
        expected=(origin[0]+10+F(t,10**9)+rx,20+ry,30+z)
        speed=(1+(3*a-4*c)/F(5)-ry/2,2+(4*a+3*c)/F(5)+rx/2,3+d)
        # use exact rational division even if all components zero
        q=g.transform('desk','root',p,v,s);assert q==(expected,speed);checks+=6
        assert g.transform('root','desk',*q,s)==(p,v);checks+=6
        native=w.project(n.FRAME,'root',*g.transform('desk',n.FRAME,p,v,s));assert native==(t,*q);checks+=7
        assert compile_route(g,'desk','root',s).apply(p,v,s)==q;checks+=6
        assert compile_route(g,'root','desk',s).apply(*q,s)==(p,v);checks+=6
    a=g.transform('desk','root',Z,Z,s)[0];c=g.transform('desk','root',(F(1,100),0,0),Z,s)[0]
    assert sum((x-y)**2 for x,y in zip(a,c))==F(1,10000);checks+=1
    assert float(a[0])==float(c[0]);checks+=1 # negative control for naive cosmic float
    rejections=reject(lambda:g.transform('desk','root',Z,Z,s.advance(1)))+reject(lambda:g.transform('desk','root',(0.01,0,0),Z,s))+reject(lambda:g.transform('unknown','root',Z,Z,s))+reject(lambda:compile_route(g,'desk','root',s).apply(Z,Z,s.advance(1)))
    return checks,rejections


def run(root):
    result=[]
    for i in range(2):
        p=root/f'w{i}.db';w=n.World(p);checks=bad=0;pins=[];commits=0
        try:
            for t in (0,10**6,2*10**6):
                if t:
                    old=b;cmd=n.command(f't{t}',commits,'step',to=t);r=w.execute('coordinator',cmd,1);assert w.execute('coordinator',cmd,1)==r;commits+=1
                    bad+=reject(lambda:verify(w,old))
                before=audit.snapshot(w);b=bind(w);pins.append(b.pin);c,k=check(w,b);checks+=c;bad+=k
                assert verify(w,b).pin==b.pin;assert audit.snapshot(w)==before
            w.checkpoint();before=audit.snapshot(w);w.close();w=n.World(p);assert audit.snapshot(w)==before;assert verify(w,b).pin==b.pin
            cp=root/f'copy{i}.db';assert n.recover_copy(p,cp)==before['state']
            with closing(n.World(cp)) as other:assert verify(other,b).pin==b.pin;assert audit.snapshot(other)==before
            result.append(dict(checks=checks,rejections=bad,pins=pins,commits=commits,retries=commits,head=digest(before)))
        finally:w.close()
    assert result[0]==result[1]
    return dict(worlds=2,snapshots=6,commits=4,retries=4,checks=sum(x['checks'] for x in result),rejections=sum(x['rejections'] for x in result),reopens=2,recover_copies=2,results=result,scope='read-only synthetic instantaneous moving room bound to native static projection; no native moving frame activation')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:print(json.dumps(run(Path(td)),sort_keys=True,indent=2))
