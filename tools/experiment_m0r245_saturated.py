"""Independent exact endpoint, integer-minimum and matched cost checks."""
from fractions import Fraction as F
import random,json,sys,time,statistics,tracemalloc
from src.saturated_bed_candidate import batch,exchange

def fixtures():
    rng=random.Random(245); cases=[]
    # Equal bases and very small solid stocks/areas ensure submerged with finite W.
    for i in range(300):
        g=(1+i%3,0,1+(i//3)%3,0,2000,1,2)
        s=(2*rng.randrange(3),2*rng.randrange(3)); d=2*rng.randint(-s[1]//2,s[0]//2)
        # For 1/2 porosity, total bed thickness (in water-ng equivalent) <= sum solids; W>=3*sum solids ensures submergence.
        w=rng.randint(28,40)
        cases.append((g,s,w,d))
    for i in range(300):
        g=(1000*(1+i%3),-10,1000*(1+(i//3)%3),5,2500,1,3)
        s=(5*10**9*rng.randrange(1,10),5*10**9*rng.randrange(1,10)); d=5*10**9*rng.randint(-s[1]//(5*10**9),s[0]//(5*10**9))
        w=10**12+rng.randrange(500000000000)
        cases.append((g,s,w,d))
    return cases

def oracle(g,solids,w):
    a,z,A,Z,rho,p,q=g
    ans=[]
    for area,base,s,m in zip((a,A),(z,Z),solids,w):
        # Water throughout the layer up to local stage, subtract displaced solid
        # water, add solid. Integrals of elevation over depth, not centroids.
        volume=F(s*q,rho*1000*(q-p)); b=base+volume/area
        top=b+F(m,10**6*area)
        integral=10**6*area*(top*top-base*base)/2
        excess=F(rho-1000,rho)*s*(b+base)/2
        ans.append((integral+excess)*F(981,10**17))
    return sum(ans)

def rejects():
    valid=(1,0,1,0,2000,1,2)
    invalid=[((0,0,1,0,2000,1,2),(2,2),40,0), (valid,(1,2),40,0), (valid,(2,2),40,3), (valid,(2,2),-1,0), ((1,0,1,10,2000,1,2),(2,2),1,0), (valid,(2,2),40,1), ((1,0,1,0,2000,2,2),(2,2),40,0), (valid,(True,2),40,0)]
    for args in invalid:
        try:exchange(*args)
        except ValueError:pass
        else:raise AssertionError(args)
    return len(invalid)

def science():
    cases=fixtures(); results=batch(cases); assert results==batch(cases,cached=True)
    summary=dict(cases=len(cases),endpoints=0,exhaustive_allocations=0,neighbor_checks=0,energy_checks=0,datum_checks=0,positive_unadjusted_gap=0,zero_unadjusted_gap=0,positive_delta=0,negative_delta=0,zero_delta=0,zero_surface_endpoints=0,max_gap_J=F(0),max_stage_quantum_mm=F(0),rejects=rejects())
    for (g,s,W,d),(before,after,gap) in zip(cases,results):
        t=(s[0]-d,s[1]+d); assert sum(t)==sum(s)
        for ss,(beds,pore,stage,w,e) in ((s,before),(t,after)):
            summary['endpoints']+=1
            assert sum(w)==W and min(w)>=0 and all(v.denominator==1 for v in pore)
            assert e==oracle(g,ss,w);summary['energy_checks']+=1
            for k in (w[0]-1,w[0]+1):
                if 0<=k<=W:
                    other=oracle(g,ss,(k,W-k));assert e<=other and (k>w[0] or e<other);summary['neighbor_checks']+=1
            if W<=40:
                vals=[(oracle(g,ss,(k,W-k)),k) for k in range(W+1)]; assert (e,w[0])==min(vals);summary['exhaustive_allocations']+=len(vals)
            a,z,A,Z,rho,p,q=g
            local=(beds[0]+F(w[0],10**6*a),beds[1]+F(w[1],10**6*A))
            assert abs(local[0]-local[1])<=F(1,2*10**6*a)+F(1,2*10**6*A)
            summary['max_stage_quantum_mm']=max(summary['max_stage_quantum_mm'],abs(local[0]-local[1]))
            summary['zero_surface_endpoints']+=int(0 in w)
        assert sum(before[1])==sum(after[1]) and before[2]==after[2]
        assert gap==oracle(g,t,before[3])-after[4]>=0
        summary['positive_unadjusted_gap']+=int(gap>0);summary['zero_unadjusted_gap']+=int(gap==0);summary['max_gap_J']=max(summary['max_gap_J'],gap)
        de=after[4]-before[4];summary['positive_delta' if de>0 else 'negative_delta' if de<0 else 'zero_delta']+=1
        a,z,A,Z,rho,p,q=g
        b2,a2,gap2=exchange((a,z+17,A,Z+17,rho,p,q),s,W,d)
        assert a2[4]-b2[4]==de and gap2==gap;summary['datum_checks']+=1
    return summary

def cost():
    cases=fixtures(); expected=batch(cases); pairs=[]
    for i in range(5):
        times={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter();res=batch(cases,cached=cached);times[cached]=time.perf_counter()-t;assert res==expected
        pairs.append([times[False],times[True]])
    peaks=[]
    for cached in (False,True):
        tracemalloc.start();res=batch(cases,cached=cached);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert res==expected
    ratios=[b/a for a,b in pairs];m=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs=pairs,ratios=ratios,median_ratio=m,wins=wins,peaks=peaks,decision='OPT_IN_REPEATED_GEOMETRY_ONLY' if m<=.95 and wins>=4 and peaks[1]<=1.10*peaks[0] else 'NOT_ADOPTED')

if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,indent=2,default=str))
