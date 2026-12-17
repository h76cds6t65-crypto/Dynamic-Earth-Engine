"""I51 common mesh + pinned native E/D demands, exact layered/pore stocks.
Split method: common FV transport has first claim on opening suspension;
D uses only its remainder. No bedload, friction or dynamic sea topology yet.
Independent candidate, not a native authority migration.
"""
from fractions import Fraction as F
from pathlib import Path
from collections import deque
import json, subprocess
from src.coast_mixed_surface import Surface
from src.coast_mixed_support import NG, WATER, require
from src.r02_epoch_ledger import pin
from src.r02_joint_checkpoint import wire, unstock
from src.r02_epoch_physics import fraction
from src.r02_integer_solid_epoch import stage
from src.e018_subcycle import subcycle_bed
from src.m1_authority_bridge import config
from src import m1_authority_coast as native

PHI=(F(21,53),F(2,5),F(1,2))
MODEL='i55-layered-local-surface-v1'


def mass(rows): return sum((m for _,m in rows),F(0))


def geometry(a,b,datum,area):
    bulk=sum((m/2650/(1-PHI[p]) for p,m in a+b),F(0))
    return datum+bulk/area,bulk-mass(a+b)/2650


def layers(a,b,out,inc,target):
    """Native layer order: top-first withdrawal, fresh phi=0.4 deposit,
    then target refill/reclassify without changing material inventory."""
    require(0<=out<=mass(a) and inc>=0 and target>=0,'active donor')
    opening=mass(a+b); rem=out; kept=[]
    for p,m in a:
        q=min(m,rem);rem-=q
        if m>q:kept.append((p,m-q))
    a=([(1,inc)] if inc else [])+kept;b=list(b)
    active=mass(a)
    while b and active<target:
        p,m=b.pop(0);q=min(m,target-active);a.append((p,q));active+=q
        if m>q:b.insert(0,(p,m-q))
    while active>target:
        p,m=a.pop();q=min(m,active-target);active-=q;b.insert(0,(p,q))
        if m>q:a.append((p,m-q))
    require(mass(a+b)==opening-out+inc and mass(a)==min(target,mass(a+b)),'layer closure')
    return tuple(a),tuple(b)


def decode_layers(s):
    return tuple((tuple((p,fraction(m)) for p,m in a),tuple((p,fraction(m)) for p,m in b),fraction(w)) for a,b,w in s['layers'])


def local_demands(x,areas,ls,sea,dt):
    cells=[dict(h=float(r[0]/area),q=[float(v/area) for v in r[1:3]],A=[float(mass(a))],S=[float(r[3])]) for r,area,(a,b,p) in zip(x,areas,ls,strict=True)]
    inp=dict(config=config()['material'],cells=cells,dt=float(dt),sea=sea)
    script=Path(__file__).with_name('native_local.cjs')
    proc=subprocess.run(['node',str(script),str(native.WORKER.with_name('m0r268_material_registry.js'))],input=json.dumps(inp),text=True,capture_output=True,check=True,timeout=15)
    rows=json.loads(proc.stdout);out={}
    for i,k,v in rows:
        require(type(i) is int and 0<=i<len(x) and not sea[i] and k in ('E','D') and (i,k) not in out and v>=0,'native demand identity')
        out[i,k]=F(v)
    require(set(out)=={(i,k) for i,r in enumerate(x) if r[0] and not sea[i] for k in ('E','D')},'native demand coverage')
    return out


class LayeredSurface:
    def __init__(self,source,mask):
        self.surface=Surface(source,mask); m=self.surface;self.keys=m.mesh.keys;self.area=m.area;self.sea=m.sea
        self.target=tuple(t for a,b,p,t,d in m.layers);self.datum=tuple(d for a,b,p,t,d in m.layers)
        self.level=F(source['physical']['coast']['level'],1000)
        ls=tuple((a,b,p) for a,b,p,t,d in m.layers);x=m.validate(m.initial)
        self.water0=sum(r[0]+v[2] for r,v in zip(x,ls));self.solid0=sum(r[3]+mass(v[0]+v[1]) for r,v in zip(x,ls));self.carbon0=m.carbon0
        self.initial=dict(m.initial,model=MODEL,context=pin([m.context,MODEL]),layers=wire(ls))
        self.validate(self.initial)

    def check_sea(self,ls):
        # Native millimetre wet-connectivity convention, on the actual shared faces.
        wet=[(geometry(a,b,d,ar)[0]*1000)//1<=self.level*1000 for (a,b,p),d,ar in zip(ls,self.datum,self.area)]
        adj=[[] for _ in wet]; boundary=set()
        for i,j,*_ in self.surface.mesh.faces:
            if j is None:boundary.add(i)
            else:adj[i].append(j);adj[j].append(i)
        seen={i for i in boundary if wet[i]};q=deque(sorted(seen))
        while q:
            for j in adj[q.popleft()]:
                if wet[j] and j not in seen:seen.add(j);q.append(j)
        require(tuple(i in seen for i in range(len(wet)))==self.sea,'dynamic sea topology unsupported')

    def validate(self,s):
        require(set(s)==set(self.initial) and s['model']==MODEL and s['context']==self.initial['context'] and type(s['tick']) is int and 0<=s['tick']<2**63,'state identity')
        x=unstock(s['stocks']);ls=decode_layers(s);tags=s['carbon'];require(len(x)==len(ls)==len(self.keys) and set(tags)==set(self.keys),'support')
        for k,r,(a,b,p),area,d,target in zip(self.keys,x,ls,self.area,self.datum,self.target,strict=True):
            require(all(type(i) is int and 0<=i<3 and m>0 for i,m in a+b) and mass(a)==min(target,mass(a+b)),'layer target')
            # Native integer pore projection may exceed exact capacity by <1 ng.
            require(0<=p<=geometry(a,b,d,area)[1]+(F(1,WATER) if s['tick']==0 else 0),'pore capacity')
            require(r[0]>=0 and r[3]>=0 and (r[0] or not any(r[1:])),'dry stock')
            t=tags[k];require(type(t) is list and len(t)==2 and all(type(v) is int and v>=0 for v in t) and t[0]<=mass(a+b)*NG and t[1]<=r[3]*NG,'carbon capacity')
        self.check_sea(ls)
        if s['tick']:
            for r,(a,b,p),d,ar,sea in zip(x,ls,self.datum,self.area,self.sea):
                if sea:
                    h,cap=geometry(a,b,d,ar);require(r==(max(F(0),(self.level-h)*ar),F(0),F(0),F(0)) and p==cap,'sea reset')
        rain,si,so,ex=(fraction(s[k]) for k in ('rain','sea_in','sea_out','solid_out'))
        require(min(rain,si,so,ex)>=0 and type(s['carbon_out']) is int and s['carbon_out']>=0,'ledger')
        require(sum(r[0]+v[2] for r,v in zip(x,ls))==self.water0+rain+si-so and sum(r[3]+mass(v[0]+v[1]) for r,v in zip(x,ls))+ex==self.solid0 and sum(map(sum,tags.values()))+s['carbon_out']==self.carbon0,'inventory')
        return x,ls

    def __call__(self,s,kind,q):
        require(kind=='advance' and set(q)=={'opening','dt_ns'} and q['opening']==pin(s),'operation/opening')
        dt=q['dt_ns'];require(type(dt) is int and 0<dt<=1000000 and s['tick']+dt<2**63,'time bound')
        old,ls=self.validate(s);step=F(dt,10**9);keys=self.keys
        geom=[geometry(a,b,d,ar) for (a,b,p),d,ar in zip(ls,self.datum,self.area)]
        rain=[F(0) if sea else ar*step/100000 for ar,sea in zip(self.area,self.sea)]
        x=tuple((r[0]+w,*r[1:]) for r,w in zip(old,rain));dem=local_demands(x,self.area,ls,self.sea,step)
        y,log=subcycle_bed(self.surface.mesh,x,step,1,tuple(g[0] for g in geom),ratio=1)
        moves=[];out=[F(0)]*len(keys);mixed=0
        for fi,(i,j,l,r) in enumerate(log[0][2]):
            require(l[0]==r[0] and l[3]==r[3],'shared face')
            if j is None:require(not l[0] and not l[3],'wall');continue
            if l[0]:mixed+=('/t' in keys[i])!=('/t' in keys[j])
            if l[3]:
                a,b=(i,j) if l[3]>0 else (j,i);out[a]+=abs(l[3]);moves.append((f'T:{fi}',(keys[a],1),(keys[b],1),abs(l[3])*NG))
        ed=[]
        for i,(k,r,(a,b,p)) in enumerate(zip(keys,x,ls)):
            e=min(mass(a),dem.get((i,'E'),F(0)));d=min(r[3]-out[i],dem.get((i,'D'),F(0)))
            require(d>=0,'opening suspension budget');ed.append((e,d))
            if e:moves.append(('E:'+k,(k,0),(k,1),e*NG))
            if d:moves.append(('D:'+k,(k,1),(k,0),d*NG))
        m={k:(mass(a+b)*NG,r[3]*NG) for k,r,(a,b,p) in zip(keys,x,ls)};nm,t,paid=stage(m,s['carbon'],moves)
        z=[];nl=[];local=[];drymoves=[];imp=[sum((r[j] if b is not None else 0)-l[j] for _,b,l,r in log[0][2]) for j in (1,2)];local_imp=[F(0),F(0)]
        for i,(k,r,(a,b,p),(e,d),ar,datum,target) in enumerate(zip(keys,y,ls,ed,self.area,self.datum,self.target)):
            a,b=layers(a,b,e,d,target);susp=r[3]+e-d;require(nm[k]==(mass(a+b)*NG,susp*NG),'paid carrier')
            g=geometry(a,b,datum,ar);release=max(F(0),p-g[1]);v=r[0]+release;fill=min(v,g[1]-(p-release));p=p-release+fill
            qx,qy=(v0*(1-fill/v) if v else F(0) for v0 in r[1:3]);v-=fill
            if not v and susp:
                drymoves.append(('dry:'+k,(k,1),(k,0),susp*NG));a,b=layers(a,b,F(0),susp,target);susp=F(0)
            z.append((v,qx,qy,susp));nl.append((a,b,p));local_imp[0]+=qx-r[1];local_imp[1]+=qy-r[2]
            local.append([k,wire((e,d,release,fill,geometry(a,b,datum,ar)[0]-geom[i][0])),wire((dem.get((i,'E'),F(0)),dem.get((i,'D'),F(0)),out[i]))])
        nm,t,drypaid=stage(nm,t,drymoves)
        si=so=ex=F(0);ce=0;reset=[];reset_imp=[F(0),F(0)]
        for i,k in enumerate(keys):
            r=z[i];a,b,p=nl[i];require(nm[k]==(mass(a+b)*NG,r[3]*NG),'dry carrier')
            if not self.sea[i]:continue
            height,cap=geometry(a,b,self.datum[i],self.area[i]);w=max(F(0),(self.level-height)*self.area[i]);delta=w+cap-r[0]-p
            si+=max(delta,0);so+=max(-delta,0);ex+=r[3];tag=t[k][1];ce+=tag;t[k][1]=0
            reset_imp[0]-=r[1];reset_imp[1]-=r[2];reset.append([k,wire((w-r[0],cap-p,r[3])),tag]);z[i]=(w,F(0),F(0),F(0));nl[i]=(a,b,cap)
        require(all(sum(r[j] for r in z)-sum(r[j] for r in old)==imp[j-1]+local_imp[j-1]+reset_imp[j-1] for j in (1,2)),'momentum ledger')
        n=dict(s,tick=s['tick']+dt,stocks=wire(z),layers=wire(nl),carbon=t,rain=wire(fraction(s['rain'])+sum(rain)),sea_in=wire(fraction(s['sea_in'])+si),sea_out=wire(fraction(s['sea_out'])+so),solid_out=wire(fraction(s['solid_out'])+ex),carbon_out=s['carbon_out']+ce)
        self.validate(n)
        return n,dict(local=local,dry=wire(drymoves),rain=wire(rain),faces=wire(log[0][2]),carbon_payments=paid+drypaid,reset=reset,mixed=mixed,cfl=log[0][-1],impulse=wire((imp,local_imp,reset_imp)))
