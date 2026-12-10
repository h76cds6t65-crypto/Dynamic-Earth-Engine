"""Frozen local source and geometry diagnostics; no runtime mutation."""
import json
from dataclasses import asdict
from fractions import Fraction as F
from decimal import Decimal as D, localcontext
from src.mixed_bed_candidate import Column,area,exchange
from src.mixed_mesh_candidate import cells

def oracle(c,dt):
    # Independent direct stock and height formula, without cached coefficients.
    e=F(0) if not c.depth else min(c.bed,c.erosion*dt*c.area)
    d=c.suspended if not c.depth else c.suspended*c.settling*dt/c.depth
    b=c.bed-e+d; s=c.suspended+e-d
    return e,d,b,s,c.datum+b/(c.density*c.area)

def dec(x): return D(x.numerator)/D(x.denominator)

def analytical(c):
    with localcontext() as ctx:
        ctx.prec=60
        k=dec(c.settling/c.depth); r=dec(c.erosion*c.area)
        f=(-k).exp()
        return dec(c.suspended)*f+r*(1-f)/k

def run():
    geometry=[]; builds0=builds1=0; all_rows=[]
    for side in (500,501):
        for mask in (set(),{(0,1),(1,0)}):
            p=cells(2,2,side,mask); cs={}
            for i,(key,(_,poly)) in enumerate(sorted(p.items())):
                a=area(poly); expected=F(side**2,10**6*(4 if '/t' in key else 1)); assert a==expected
                # identical coefficient groups across stock/datum differences
                cs[key]=Column(a,F(0) if i%4==0 else F(1,10),F(i%3,100),F(i+1,100),F(-2),F(1600),F(2,5))
            dt=F(1,4); x,n=exchange(cs,dt,cached=False); y,m=exchange(cs,dt); assert x==y
            builds0+=n; builds1+=m
            for key,r in x.items():
                c=cs[key]; e,d,b,s,z=oracle(c,dt)
                assert (r.eroded,r.deposited,r.after.bed,r.after.suspended,r.height_after)==(e,d,b,s,z)
                assert r.height_after-r.height_before==(d-e)/(c.density*c.area)
                assert r.after.bed+r.after.suspended==c.bed+c.suspended
                assert r.after.depth==c.depth and r.height_after>=c.datum
            assert sum(c.area for c in cs.values())==F(4*side**2,10**6)
            geometry.append(dict(side=side,mask=sorted(mask),cells=len(cs),direct=n,cached=m,rows={k:asdict(r) for k,r in x.items()}))
            all_rows.extend(x.values())
    convergence=[]
    for a,h,e in ((F(1,4),F(1,10),F(1,5)),(F(1,4),F(1,5),F(2,5)),(F(1,16),F(1,10),F(2,5)),(F(1,16),F(1,5),F(1,5))):
        initial=Column(a,h,F(10),F(1,10),F(-2),F(1600),e); ref=analytical(initial); errors=[]; rows=[]
        for n in (4,8,16,32):
            c=initial
            for _ in range(n):
                r=exchange({'a':c},F(1,n))[0]['a']; assert r.eroded==e*a/n; c=r.after
                assert c.bed+c.suspended==initial.bed+initial.suspended
            with localcontext() as ctx:
                ctx.prec=60; err=abs(dec(c.suspended)-ref)
            errors.append(err); rows.append(dict(n=n,suspended=c.suspended,error=str(err)))
        assert all(a>b for a,b in zip(errors,errors[1:])) and errors[-1]<=D('.001')
        convergence.append(dict(initial=asdict(initial),analytic=str(ref),rows=rows))
    # finite exhaustion and full settling, pure processes
    b=Column(F(1,4),F(1,10),F(1,100),F(0),F(-2),F(1600),F(1),F(0))
    r=exchange({'a':b},F(1))[0]['a']; assert r.after.bed==0 and r.after.suspended==b.bed
    s=Column(F(1,4),F(1,100),F(0),F(1),F(-2),F(1600),F(0))
    q=exchange({'a':s},F(1))[0]['a']; assert q.after.suspended==0 and q.after.bed==1
    return dict(geometry=geometry,convergence=convergence,coefficient_builds=[builds0,builds1],cells=len(all_rows),eroded_cells=sum(r.eroded>0 for r in all_rows),deposited_cells=sum(r.deposited>0 for r in all_rows),dry_cells=sum(r.before.depth==0 for r in all_rows),max_abs_height_change_m=max(abs(r.height_after-r.height_before) for r in all_rows),solid_residual_kg=0,exhaustion=asdict(r),full_settling=asdict(q))

if __name__=='__main__': print(json.dumps(run(),default=str,sort_keys=True,indent=2))
