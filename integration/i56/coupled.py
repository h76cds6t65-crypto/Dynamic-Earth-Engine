"""I55 layers with native bedload and shared proportional E/B, D/T budgets.
One synchronous face update; rational mass, integer aggregate carbon.
No history migration, dynamic topology, friction or formal admission.
"""
from fractions import Fraction as F
from pathlib import Path
import json, subprocess, math
from layered import LayeredSurface, MODEL as PARENT, geometry, layers, mass, local_demands, native, config
from src.coast_mixed_support import NG, require
from src.r02_epoch_ledger import pin
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.r02_integer_solid_epoch import stage
from src.e018_subcycle import subcycle_bed

MODEL='i56-layered-coupled-bedload-v1'


def bed_demands(x,areas,ls,sea,dt,mesh):
    cells=[dict(h=float(r[0]/ar),q=[float(v/ar) for v in r[1:3]],A=[float(mass(a))]) for r,ar,(a,b,p) in zip(x,areas,ls,strict=True)]
    faces=[(fi,i,j,L,f.nx,f.ny) for fi,(i,j,L,f) in enumerate(mesh.faces)]
    inp=dict(config=config()['material'],cells=cells,dt=float(dt),sea=sea,faces=faces)
    proc=subprocess.run(['node',str(Path(__file__).with_name('native_b.cjs')),str(native.WORKER.with_name('m0r268_material_registry.js'))],input=json.dumps(inp),text=True,capture_output=True,check=True,timeout=15)
    out={}
    for fi,i,j,v in json.loads(proc.stdout):
        require(type(fi) is int and 0<=fi<len(faces) and fi not in out and type(i) is int and type(j) is int,'B identity')
        a,b=mesh.faces[fi][:2];require(b is not None and (i,j) in ((a,b),(b,a)) and not sea[i] and not sea[j] and x[i][0] and mass(ls[i][0]) and math.isfinite(v) and v>=0,'B support')
        out[fi]=(i,j,F(v))
    return out


def pay(opening, demands):
    """One exact proportional cap per opening carrier; no incoming credit."""
    groups={}; seen=set()
    for name,i,j,c,d,v in demands:
        require(type(name) is str and name not in seen and i in opening and j in opening and c in (0,1) and d in (0,1) and (i,c)!=(j,d) and type(v) is F and v>=0,'demand identity')
        seen.add(name);groups.setdefault((i,c),[]).append((name,i,j,c,d,v))
    out=[]
    for (i,c),rows in sorted(groups.items()):
        stock=opening[i][c];total=sum((r[-1] for r in rows),F(0));require(type(stock) is F and stock>=0,'opening stock')
        scale=min(F(1),stock/total) if total else F(1)
        out.extend((*r,r[-1]*scale) for r in rows)
    return sorted(out)


class CoupledSurface(LayeredSurface):
    def __init__(self,source,mask):
        super().__init__(source,mask)
        self.initial=dict(self.initial,model=MODEL,context=pin([self.initial['context'],MODEL]))
        self.validate(self.initial)

    def validate(self,s):
        require(s.get('model')==self.initial['model'],'coupled model')
        return super().validate(dict(s,model=PARENT))

    def __call__(self,s,kind,q):
        require(kind=='advance' and set(q)=={'opening','dt_ns'} and q['opening']==pin(s),'operation/opening')
        dt=q['dt_ns'];require(type(dt) is int and 0<dt<=1000000 and s['tick']+dt<2**63,'time bound')
        old,ls=self.validate(s);step=F(dt,10**9);keys=self.keys;mesh=self.surface.mesh
        geom=[geometry(a,b,d,ar) for (a,b,p),d,ar in zip(ls,self.datum,self.area)]
        rain=[F(0) if sea else ar*step/100000 for ar,sea in zip(self.area,self.sea)]
        x=tuple((r[0]+w,*r[1:]) for r,w in zip(old,rain));ed=local_demands(x,self.area,ls,self.sea,step);bd=bed_demands(x,self.area,ls,self.sea,step,mesh)
        y,log=subcycle_bed(mesh,x,step,1,tuple(g[0] for g in geom),ratio=1)
        demands=[];mixed=0
        for fi,(i,j,l,r) in enumerate(log[0][2]):
            require(l[0]==r[0] and l[3]==r[3],'shared face')
            if j is None:require(not l[0] and not l[3],'wall');continue
            if l[0]:mixed+=('/t' in keys[i])!=('/t' in keys[j])
            if l[3]:
                a,b=(i,j) if l[3]>0 else (j,i);demands.append((f'T:{fi}',a,b,1,1,abs(l[3])))
            if fi in bd:
                a,b,v=bd[fi];demands.append((f'B:{fi}',a,b,0,0,v))
        for (i,k),v in ed.items():
            c=0 if k=='E' else 1;demands.append((k+':'+keys[i],i,i,c,1-c,v))
        opening={i:(mass(a),r[3]) for i,(r,(a,b,p)) in enumerate(zip(x,ls))};payments=pay(opening,demands)
        out=[F(0)]*len(keys);inc=out[:];susp=[r[3] for r in x];moves=[];facepaid={}
        for name,i,j,c,d,v,w in payments:
            if c==0:out[i]+=w
            else:susp[i]-=w
            if d==0:inc[j]+=w
            else:susp[j]+=w
            if w:moves.append((name,(keys[i],c),(keys[j],d),w*NG))
            if name.startswith('T:'):facepaid[int(name[2:])]=w if mesh.faces[int(name[2:])][0]==i else -w
        # Replace only preliminary suspension receipts, not water/momentum.
        faces=tuple((i,j,(*l[:3],facepaid.get(fi,F(0))),(*r[:3],facepaid.get(fi,F(0)))) for fi,(i,j,l,r) in enumerate(log[0][2]))
        m={k:(mass(a+b)*NG,r[3]*NG) for k,r,(a,b,p) in zip(keys,x,ls)};nm,t,paid=stage(m,s['carbon'],moves)
        z=[];nl=[];local=[];drymoves=[];imp=[sum((r[j] if b is not None else 0)-l[j] for _,b,l,r in faces) for j in (1,2)];local_imp=[F(0),F(0)]
        for i,(k,r,(a,b,p),ar,datum,target) in enumerate(zip(keys,y,ls,self.area,self.datum,self.target)):
            a,b=layers(a,b,out[i],inc[i],target);ss=susp[i];require(nm[k]==(mass(a+b)*NG,ss*NG),'paid carrier')
            g=geometry(a,b,datum,ar);release=max(F(0),p-g[1]);v=r[0]+release;fill=min(v,g[1]-(p-release));p=p-release+fill
            qx,qy=(v0*(1-fill/v) if v else F(0) for v0 in r[1:3]);v-=fill
            if not v and ss:
                drymoves.append(('dry:'+k,(k,1),(k,0),ss*NG));a,b=layers(a,b,F(0),ss,target);ss=F(0)
            z.append((v,qx,qy,ss));nl.append((a,b,p));local_imp[0]+=qx-r[1];local_imp[1]+=qy-r[2]
            local.append([k,wire((out[i],inc[i],release,fill,geometry(a,b,datum,ar)[0]-geom[i][0]))])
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
        return n,dict(local=local,solid=wire(payments),dry=wire(drymoves),rain=wire(rain),faces=wire(faces),carbon_payments=paid+drypaid,reset=reset,mixed=mixed,cfl=log[0][-1],impulse=wire((imp,local_imp,reset_imp)))
