"""I57 derivative: bounded solid transfer feedback and explicit momentum rounding.
Stock remains exact; no global stock truncation. Sub-ng debt is numerical history.
"""
from fractions import Fraction as F
from collections import defaultdict
from coast_friction import FrictionSurface, bed_demands, pay, geometry, layers, mass, local_demands, NG, require, pin, wire, fraction, stage, subcycle_bed, friction
from src.mixed_quantum_feedback_candidate import integer_proposals

MODEL='i58-coast-bounded-solid-momentum-v1'
SUB=2**32
MOM=10**15


def debt_key(row):
    name,i,j,c,d,*_=row
    return f'{name}|{i}|{j}|{c}|{d}'


def bounded_pay(opening,demands,debts):
    # The original proportional cap is applied before lattice feedback.
    ideal=pay(opening,demands);groups=defaultdict(list);new={};rec=[];out=[]
    for row in ideal:groups[row[1],row[3]].append(row)
    for (i,c),rows in sorted(groups.items()):
        stock=int(opening[i][c]*NG)
        # Native stock may start off-lattice. Floor the budget, never the stock.
        ds={debt_key(r):int(r[-1]*NG*SUB) for r in rows}
        carry={k:debts.get(k,0) if v else 0 for k,v in ds.items()}
        # If the opening fractional capacity or feedback cannot pay all demands,
        # fall back to floor-only payments. Explicitly discard numerical debt.
        try:
            paid,rem=integer_proposals(stock,ds,carry,SUB);mode='feedback'
        except ValueError:
            paid={k:v//SUB for k,v in ds.items()};rem={k:0 for k in ds};mode='floor_cap'
            require(sum(paid.values())<=stock,'floor cap')
        for r in rows:
            k=debt_key(r);v=ds[k];q=paid[k];old=debts.get(k,0);n=rem[k]
            if n:new[k]=n
            # Cancellation may include current demand remainder, prior debt, or both.
            cancelled=v+old-q*SUB-n
            require(cancelled>=0 and 0<=n<SUB,'debt closure')
            rec.append([k,v,old,q,n,cancelled,mode])
            out.append((*r[:-1],F(q,NG)))
    present={r[0] for r in rec}
    for k,v in sorted(debts.items()):
        if k not in present:rec.append([k,0,v,0,0,v,'inactive'])
    return sorted(out),new,sorted(rec)


def round_momentum(q):
    # Signed truncation towards zero cannot increase kinetic energy at fixed v.
    return F(int(q*MOM),MOM)


class BoundedSurface(FrictionSurface):
    def __init__(self,source,mask):
        super().__init__(source,mask)
        self.initial=dict(self.initial,model=MODEL,context=pin([self.initial['context'],MODEL,SUB,MOM]),debts={})
        self.allowed_debts={debt_key((k+':'+name,i,i,c,1-c)) for i,name in enumerate(self.keys) for k,c in [('E',0),('D',1)] if not self.sea[i]}
        for fi,(i,j,*_) in enumerate(self.surface.mesh.faces):
            if j is None:continue
            for a,b in [(i,j),(j,i)]:
                self.allowed_debts.add(debt_key((f'T:{fi}',a,b,1,1)))
                if not self.sea[a] and not self.sea[b]:self.allowed_debts.add(debt_key((f'B:{fi}',a,b,0,0)))
        self.validate(self.initial)

    def validate(self,s):
        if 'debts' not in self.initial: return super().validate(s)
        require(s.get('model')==MODEL and type(s.get('debts')) is dict and all(type(k) is str and type(v) is int and 0<v<SUB for k,v in s['debts'].items()),'bounded state')
        require(set(s['debts'])<=self.allowed_debts,'debt support')
        x,ls=super().validate(s)
        if s['tick']:require(all((q*MOM).denominator==1 for r in x for q in r[1:3]),'momentum lattice')
        return x,ls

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
        opening={i:(mass(a),r[3]) for i,(r,(a,b,p)) in enumerate(zip(x,ls))};payments,debt,feedback=bounded_pay(opening,demands,s['debts'])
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
        z=[];nl=[];local=[];drymoves=[];rounding=[];round_imp=[F(0),F(0)];imp=[sum((r[j] if b is not None else 0)-l[j] for _,b,l,r in faces) for j in (1,2)];local_imp=[F(0),F(0)]
        for i,(k,r,(a,b,p),ar,datum,target) in enumerate(zip(keys,y,ls,self.area,self.datum,self.target)):
            a,b=layers(a,b,out[i],inc[i],target);ss=susp[i];require(nm[k]==(mass(a+b)*NG,ss*NG),'paid carrier')
            g=geometry(a,b,datum,ar);release=max(F(0),p-g[1]);v=r[0]+release;fill=min(v,g[1]-(p-release));p=p-release+fill
            qx,qy=(v0*(1-fill/v) if v else F(0) for v0 in r[1:3]);v-=fill
            if not v and ss:
                drymoves.append(('dry:'+k,(k,1),(k,0),ss*NG));a,b=layers(a,b,F(0),ss,target);ss=F(0)
            local_imp[0]+=qx-r[1];local_imp[1]+=qy-r[2]
            rx,ry=round_momentum(qx),round_momentum(qy);rounding.append((rx-qx,ry-qy));round_imp[0]+=rx-qx;round_imp[1]+=ry-qy
            z.append((v,rx,ry,ss));nl.append((a,b,p))
            local.append([k,wire((out[i],inc[i],release,fill,geometry(a,b,datum,ar)[0]-geom[i][0]))])
        nm,t,drypaid=stage(nm,t,drymoves)
        si=so=ex=F(0);ce=0;reset=[];reset_imp=[F(0),F(0)]
        for i,k in enumerate(keys):
            r=z[i];a,b,p=nl[i];require(nm[k]==(mass(a+b)*NG,r[3]*NG),'dry carrier')
            if not self.sea[i]:continue
            height,cap=geometry(a,b,self.datum[i],self.area[i]);w=max(F(0),(self.level-height)*self.area[i]);delta=w+cap-r[0]-p
            si+=max(delta,0);so+=max(-delta,0);ex+=r[3];tag=t[k][1];ce+=tag;t[k][1]=0
            reset_imp[0]-=r[1];reset_imp[1]-=r[2];reset.append([k,wire((w-r[0],cap-p,r[3])),tag]);z[i]=(w,F(0),F(0),F(0));nl[i]=(a,b,cap)
        require(all(sum(r[j] for r in z)-sum(r[j] for r in old)==imp[j-1]+drag_imp[j-1]+local_imp[j-1]+round_imp[j-1]+reset_imp[j-1] for j in (1,2)),'momentum ledger')
        n=dict(s,debts=debt,tick=s['tick']+dt,stocks=wire(z),layers=wire(nl),carbon=t,rain=wire(fraction(s['rain'])+sum(rain)),sea_in=wire(fraction(s['sea_in'])+si),sea_out=wire(fraction(s['sea_out'])+so),solid_out=wire(fraction(s['solid_out'])+ex),carbon_out=s['carbon_out']+ce)
        self.validate(n)
        return n,dict(local=local,solid=wire(payments),dry=wire(drymoves),rain=wire(rain),faces=wire(faces),carbon_payments=paid+drypaid,reset=reset,mixed=mixed,cfl=log[0][-1],impulse=wire((imp,drag_imp,local_imp,round_imp,reset_imp)),friction=wire(drag),rounding=wire(rounding),feedback=feedback)
