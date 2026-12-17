"""Opt-in mixed coastal surface FV, fixed layered bed and fixed sea mask.
Independent relative clock; source snapshot is immutable, not a history migration.
Fraction extensive water/suspension, integer carbon; no dynamic bed or pore flux.
"""
from fractions import Fraction as F
from src.coast_mixed_support import support,view,NG,WATER,require
from src.r02_independent_support import Patch,stitch
from src.mixed_exchange_candidate import geometry_from_cells
from src.e018_subcycle import subcycle_bed
from src.r02_integer_solid_remap import integer_partition
from src.r02_integer_solid_epoch import stage
from src.r02_joint_checkpoint import wire,unstock
from src.r02_epoch_physics import fraction
from src.r02_epoch_ledger import pin
from src.m1_authority_coast import geom

MODEL='i51-mixed-coast-fixed-layer-surface-v1'


class Surface:
    def __init__(self,source,mask):
        from src.m1_coast_solid_carbon import check_sources
        check_sources()
        c=source['physical']['coast'];f=c['factor'];n=5*f;side=1000//f;s=n//2
        m=support(f,mask);v=view(source,m);self.source=pin(source)
        # Match the exact I50 polygon support; north-positive momentum.
        a=Patch('west',n,s,side,(0,0),frozenset((r,k) for r,k in mask if k<s))
        b=Patch('east',n,n-s,side,(2*side*s,0),frozenset((r,k-s) for r,k in mask if k>=s))
        self.mesh=geometry_from_cells(stitch(a,b)[0]);keys=self.mesh.keys;self.mapping=m
        self.area=tuple(m['parents'][k][1] for k in keys)
        require(self.area==tuple(map(F,self.mesh.areas)),'geometry areas')
        rows=v['cells'];self.sea=tuple(rows[k]['sea'] for k in keys)
        self.bed=tuple(F(geom(c['cells'][rows[k]['parent']],float(m['area']))[0]) for k in keys)
        self.layers=tuple((rows[k]['active_kg'],rows[k]['substrate_kg'],rows[k]['pore_m3'],rows[k]['target_kg'],rows[k]['datum_m']) for k in keys)
        self.mass={k:sum(q for _,q in rows[k]['active_kg']+rows[k]['substrate_kg'])*NG for k in keys}
        x=tuple((rows[k]['surface_m3'],rows[k]['q_area_native'][0],-rows[k]['q_area_native'][1],rows[k]['suspended_kg']) for k in keys)
        self.target=tuple(r[0] for r in x);tags={k:[0,0] for k in keys}
        for i,ks in m['groups'].items():
            for j in (0,1):
                caps={k:self.mass[k] if j==0 else rows[k]['suspended_kg']*NG for k in ks}
                for k,q in integer_partition(source['carbon'][i][j],caps).items():tags[k][j]=q
        # Original rain remainder must not be silently discarded.
        require(not any(v['native_only']['rain_remainders']),'nonzero native rain debt unsupported')
        self.context=pin([self.source,sorted(mask),list(keys),wire(self.bed),wire(self.layers)])
        self.water0=sum(r[0] for r in x);self.solid0=sum(r[3] for r in x);self.carbon0=sum(map(sum,tags.values()))
        self.initial=dict(model=MODEL,context=self.context,tick=0,stocks=wire(x),carbon=tags,rain=wire(F(0)),sea_in=wire(F(0)),sea_out=wire(F(0)),solid_out=wire(F(0)),carbon_out=0)
        self.validate(self.initial)

    def validate(self,s):
        require(set(s)==set(self.initial) and s['model']==MODEL and s['context']==self.context and type(s['tick']) is int and 0<=s['tick']<2**63,'state identity')
        x=unstock(s['stocks']);keys=self.mesh.keys;t=s['carbon'];require(len(x)==len(keys) and set(t)==set(keys),'stock support')
        for k,r,sea,target in zip(keys,x,self.sea,self.target,strict=True):
            v=t[k];require(type(v) is list and len(v)==2 and all(type(q) is int and q>=0 for q in v) and v[0]<=self.mass[k] and v[1]<=r[3]*NG,'carbon capacity')
            if sea:require(r==(target,F(0),F(0),F(0)),'fixed sea target')
        rain,si,so,out=(fraction(s[k]) for k in ('rain','sea_in','sea_out','solid_out'))
        require(min(rain,si,so,out)>=0 and type(s['carbon_out']) is int and s['carbon_out']>=0,'external ledger')
        require(sum(r[0] for r in x)==self.water0+rain+si-so and sum(r[3] for r in x)+out==self.solid0 and sum(map(sum,t.values()))+s['carbon_out']==self.carbon0,'inventory closure')
        return x

    def __call__(self,s,kind,q):
        require(kind=='advance' and set(q)=={'opening','dt_ns'} and q['opening']==pin(s),'opening or operation')
        dt=q['dt_ns'];require(type(dt) is int and 0<dt<=1000000 and s['tick']+dt<2**63,'time bound')
        old=self.validate(s);keys=self.mesh.keys;step=F(dt,10**9)
        # Same nominal native rain rate, exact volumes; no integer debt conversion.
        rain=tuple(F(0) if sea else a*step/100000 for a,sea in zip(self.area,self.sea,strict=True))
        x=tuple((r[0]+w,*r[1:]) for r,w in zip(old,rain,strict=True))
        y,log=subcycle_bed(self.mesh,x,step,1,self.bed,ratio=1)
        moves=[];mixed=0;inner=0
        for fi,(i,j,l,r) in enumerate(log[0][2]):
            require(l[0]==r[0] and l[3]==r[3],'one shared material face')
            if j is None:require(not l[0] and not l[3],'wall leakage');continue
            if l[0]:
                mixed+=('/t' in keys[i])!=('/t' in keys[j])
                inner+=self.mapping['parents'][keys[i]][0]==self.mapping['parents'][keys[j]][0]
            if l[3]:
                a,b=(i,j) if l[3]>0 else (j,i)
                moves.append((str(fi),(keys[a],1),(keys[b],1),abs(l[3])*NG))
        mass={k:(self.mass[k],r[3]*NG) for k,r in zip(keys,x,strict=True)}
        nm,t,paid=stage(mass,s['carbon'],moves)
        require(nm=={k:(self.mass[k],r[3]*NG) for k,r in zip(keys,y,strict=True)},'carrier face closure')
        # Sided impulses include wall and hydrostatic bed force, not mass sources.
        impulse=[sum((r[j] if b is not None else 0)-l[j] for _,b,l,r in log[0][2]) for j in (1,2)]
        require(all(sum(r[j] for r in y)-sum(r[j] for r in x)==v for j,v in zip((1,2),impulse)),'momentum face closure')
        si=so=out=F(0);co=0;reset=[];z=[]
        for k,r,sea,target in zip(keys,y,self.sea,self.target,strict=True):
            if sea:
                w=target-r[0];si+=max(w,0);so+=max(-w,0);out+=r[3];co+=t[k][1]
                reset.append([k,wire(w),wire(r[3]),t[k][1],wire((-r[1],-r[2]))]);t[k][1]=0;z.append((target,F(0),F(0),F(0)))
            else:z.append(r)
        require(all(sum(r[j] for r in z)-sum(r[j] for r in old)==v+sum(-r[j] for r,sea in zip(y,self.sea) if sea) for j,v in zip((1,2),impulse)),'momentum reset closure')
        n=dict(s,tick=s['tick']+dt,stocks=wire(z),carbon=t,rain=wire(fraction(s['rain'])+sum(rain)),sea_in=wire(fraction(s['sea_in'])+si),sea_out=wire(fraction(s['sea_out'])+so),solid_out=wire(fraction(s['solid_out'])+out),carbon_out=s['carbon_out']+co)
        self.validate(n)
        return n,dict(faces=wire(log[0][2]),rain=wire(rain),reset=reset,carbon_payments=paid,cfl=log[0][-1],mixed_nonzero=mixed,internal_nonzero=inner,impulse=wire(impulse))
