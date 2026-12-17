"""I56 synchronous coupled coast with native post-face, pre-pore friction.
The step body is derived from I56; earlier candidate bytes stay unchanged.
No dynamic sea topology or formal admission.
"""
from coupled import CoupledSurface, bed_demands, pay, geometry, layers, mass, local_demands, NG, require, F, pin, wire, fraction, stage, subcycle_bed
from friction import friction

MODEL='i57-layered-coupled-friction-v1'


class FrictionSurface(CoupledSurface):
    def __init__(self,source,mask):
        super().__init__(source,mask)
        self.initial=dict(self.initial,model=MODEL,context=pin([self.initial['context'],MODEL]))
        self.validate(self.initial)

    def __call__(self,s,kind,q):
        require(kind=='advance' and set(q)=={'opening','dt_ns'} and q['opening']==pin(s),'operation/opening')
        dt=q['dt_ns'];require(type(dt) is int and 0<dt<=1000000 and s['tick']+dt<2**63,'time bound')
        old,ls=self.validate(s);step=F(dt,10**9);keys=self.keys;mesh=self.surface.mesh
        geom=[geometry(a,b,d,ar) for (a,b,p),d,ar in zip(ls,self.datum,self.area)]
        rain=[F(0) if sea else ar*step/100000 for ar,sea in zip(self.area,self.sea)]
        x=tuple((r[0]+w,*r[1:]) for r,w in zip(old,rain));ed=local_demands(x,self.area,ls,self.sea,step);bd=bed_demands(x,self.area,ls,self.sea,step,mesh)
        y,log=subcycle_bed(mesh,x,step,1,tuple(g[0] for g in geom),ratio=1)
        y,drag=friction(y,self.area,step)
        drag_imp=[sum((r[1][j] for r in drag),F(0)) for j in (0,1)]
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
        require(all(sum(r[j] for r in z)-sum(r[j] for r in old)==imp[j-1]+drag_imp[j-1]+local_imp[j-1]+reset_imp[j-1] for j in (1,2)),'momentum ledger')
        n=dict(s,tick=s['tick']+dt,stocks=wire(z),layers=wire(nl),carbon=t,rain=wire(fraction(s['rain'])+sum(rain)),sea_in=wire(fraction(s['sea_in'])+si),sea_out=wire(fraction(s['sea_out'])+so),solid_out=wire(fraction(s['solid_out'])+ex),carbon_out=s['carbon_out']+ce)
        self.validate(n)
        return n,dict(local=local,solid=wire(payments),dry=wire(drymoves),rain=wire(rain),faces=wire(faces),carbon_payments=paid+drypaid,reset=reset,mixed=mixed,cfl=log[0][-1],impulse=wire((imp,drag_imp,local_imp,reset_imp)),friction=wire(drag))
