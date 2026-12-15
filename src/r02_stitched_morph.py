"""Isolated closed synchronous cross-region morphodynamics, no epoch persistence."""
from fractions import Fraction as F
from src.r02_nonflat_feedback import _advance, bed_geometry
from src.r02_joint_checkpoint import context
from src.r02_regional_workers import advance as regional_advance
from src.r02_shared_face import audit_partitions
from src.e018_subcycle import subcycle_bed
from src.mixed_shear_candidate import Material


def audit_regions(c, before, after):
    """Reconcile each region's total surface/pore water, bed/suspended solid, momentum."""
    x,b,p=before
    y,bnew,pnew,log,_,prs,_,_,_,_,_,_,_=after
    owners=c.plan.owners
    actual={o:[F(0)]*4 for o in sorted(set(owners))}
    expected={o:[F(0)]*4 for o in actual}
    for i,o in enumerate(owners):
        actual[o][0]+=y[i][0]+pnew[i]-x[i][0]-p[i]
        actual[o][3]+=y[i][3]+bnew[i]-x[i][3]-b[i]
        for d in (1,2):
            actual[o][d]+=y[i][d]-x[i][d]
            expected[o][d]-=prs[i][d+1]
    seam_count=nonzero=0
    for _,_,rs,_,_ in log:
        for i,j,l,r in rs:
            for d in range(4):
                expected[owners[i]][d]-=l[d]
                if j is not None:expected[owners[j]][d]+=r[d]
            if j is not None and owners[i]!=owners[j]:
                seam_count+=1;nonzero+=bool(l[0] or l[3])
    if actual!=expected:raise ArithmeticError('regional coupled closure')
    return dict(checks=4*len(actual),seams=seam_count,nonzero=nonzero)


def advance(pair,mesh,x,bed,pore,datum,dt,*,tick=0,workers=None,reuse_geometry=False,repeat_preparation=False,epoch=0,opening=None,ratio=1):
    """Two real regional hydraulic steps followed by the unchanged source stage.

    No persistent proposal authority. workers=None is an in-process reference
    to the regional task algorithm, not an independent process execution.
    """
    ns=dt*10**9
    if type(dt) is not F or ns.denominator!=1 or ns<=0 or type(tick) is not int or tick<0:
        raise ValueError('window clock')
    if type(repeat_preparation) is not bool:raise ValueError('preparation flag')
    if type(epoch) is not int or epoch<0:raise ValueError('epoch')
    if opening is not None and (type(opening) is not tuple or len(opening)!=5 or type(opening[1]) is not int or type(opening[2]) is not int or type(opening[3]) is not int or opening[1]!=epoch or opening[3]!=tick):raise ValueError('opening epoch/clock')
    if type(ratio) is not int or ratio not in (1,2):raise ValueError('regional ratio')
    if ratio==2 and any(not v[0] for v in x):raise ValueError('multirate fully wet mixed support')
    c=None
    if repeat_preparation:
        z=tuple(g[0] for g in bed_geometry(mesh,bed,datum))
        c=context(*pair,z,epoch)
    pids=set()
    def hydraulic(m,stocks,step,heights):
        nonlocal c
        if c is None:c=context(*pair,heights,epoch)
        if m!=c.mesh or heights!=c.bed or step!=dt:raise ValueError('hydraulic context')
        if workers is not None and set(workers)!=set(c.plan.owners):raise ValueError('worker coverage')
        if ratio==2 and workers is None:
            result=subcycle_bed(m,stocks,step,2,heights,ratio=2)
            if any(not row[0] for _,new,*_ in result[1] for row in new):raise ValueError('multirate fully wet transition')
            ids=set()
        else:
            result,ids=regional_advance(c,stocks,int(ns),2,start=tick,workers=workers,opening=opening,ratio=ratio)
        pids.update(ids)
        # regional_advance already runs this identical audit; reference repeats it.
        if repeat_preparation:audit_partitions(m,result[1],c.plan)
        return result
    result=_advance(mesh,x,bed,pore,datum,dt,Material(),True,True,reuse_geometry,hydraulic=hydraulic)
    return result,audit_regions(c,(x,bed,pore),result),pids
