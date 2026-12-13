"""Prescribed finite face receipts, not a hydrodynamic solver."""
import argparse,json,time,statistics,tracemalloc
from fractions import Fraction as Q
from itertools import product
from src.mixed_exchange_candidate import geometry
from src.mixed_sediment_candidate import transport
from src.mixed_remap_candidate import State,Stock,split,merge
W=10**15; S=10**12

def ng(x,scale):
    n=x*scale
    if n.denominator!=1: raise ValueError('noninteger diagnostic stock')
    return Stock(n.numerator)

def state(key,area,v,s,bed=Q(8)):
    return State(key,Q(area),0,'M222-fixture',ng(v,W),ng(s,S),ng(bed,S))

def moves(mesh,paths,water,solid):
    # Paths by logical identity; independent before/after formula uses direct paths.
    edges={(a,b):q for a,b,q in paths}; found=set(); transfers=[]
    for i,j,*_ in mesh.faces:
        a=mesh.keys[i];b=mesh.keys[j] if j is not None else None
        q=edges.get((a,b),-edges.get((b,a),Q(0)))
        if (a,b) in edges: found.add((a,b))
        if (b,a) in edges: found.add((b,a))
        transfers.append((i,j,(float(q),0.,0.)))
    assert found==set(edges)
    after=dict(water); expected=dict(solid); expected_faces={}
    for a,b,q in paths:
        z=solid[a]*q/water[a] if q else Q(0)
        after[a]-=q;after[b]+=q;expected[a]-=z;expected[b]+=z;expected_faces[a,b]=z
    old=tuple((float(water[k]/Q(a)),0.,0.) for k,a in zip(mesh.keys,mesh.areas))
    new=tuple((float(after[k]/Q(a)),0.,0.) for k,a in zip(mesh.keys,mesh.areas))
    initial=tuple(solid[k] for k in mesh.keys)
    actual,faces,_,res=transport(mesh,old,new,transfers,initial)
    assert actual==tuple(expected[k] for k in mesh.keys) and res==0
    for (i,j,*_),amount in zip(mesh.faces,faces):
        a=mesh.keys[i];b=mesh.keys[j] if j is not None else None
        assert amount==expected_faces.get((a,b),-expected_faces.get((b,a),Q(0)))
    assert sum(after.values())==sum(water.values()) and sum(actual)==sum(initial)
    assert all(v>=0 for v in after.values()) and all(s>=0 and (after[k]>0 or s==0) for k,s in zip(mesh.keys,actual))
    return after,dict(zip(mesh.keys,actual)),sum(q!=0 for q in faces)

def case(coarse,fine,direction,v,outfrac,infrac,hetero):
    L,C,R='r0c0','r0c1','r0c2'; children=[C+f'/t{i}' for i in range(4)]
    src,dst,cin,cout=(L,R,children[0],children[2]) if direction==1 else (R,L,children[2],children[0])
    water={L:2*v,C:4*v,R:2*v};solid={L:6*v,C:8*v,R:2*v}
    parent=state(C,1,water[C],solid[C]); ch,_=split(parent,1000,Q(0));assert merge(ch,1000,Q(0))[0]==parent
    fw={k:water[k] for k in (L,R)};fs={k:solid[k] for k in (L,R)}
    for i,c in enumerate(ch):
        fw[c.key]=c.water.exact/W;fs[c.key]=c.suspended.exact/S
        if hetero:fs[c.key]+=(v if i==0 else -v if i==2 else 0)
    assert sum(fs.values())==sum(solid.values())
    qout=v*outfrac;qin=v*infrac
    ca,cs,cf=moves(coarse,[(src,C,qin),(C,dst,qout)],water,solid)
    fa,ff,nf=moves(fine,[(src,cin,qin),(cout,dst,qout)],fw,fs)
    post=tuple(state(k,Q(1,4),fa[k],ff[k],Q(2)) for k in children)
    merged,_=merge(post,1000,Q(1000000))
    assert merged.water.exact/W==ca[C] and merged.solid.exact/S==8
    actual={L:ff[L],C:merged.suspended.exact/S,R:ff[R]}
    delta=tuple(actual[k]-cs[k] for k in (L,C,R))
    expected=(fs[cout]/fw[cout]-solid[C]/water[C])*qout
    assert delta==( (Q(0),-expected,expected) if direction==1 else (expected,-expected,Q(0)))
    assert sum(delta)==0
    assert (not any(delta))== (not hetero or not qout)
    return dict(direction=direction,v=str(v),outfrac=str(outfrac),infrac=str(infrac),hetero=hetero,delta=list(map(str,delta)),dry_children=sum(fa[k]==0 for k in children),nonzero_faces=cf+nf,coarse_water=list(map(str,ca.values())),fine_water=[str(fa[k]) for k in fine.keys],coarse_solid=list(map(str,cs.values())),fine_solid=[str(ff[k]) for k in fine.keys])

def negative_controls():
    m=geometry(1,3,1000,set()); old=((.25,0.,0.),(0.,0.,0.),(.25,0.,0.));stock=(Q(1),Q(0),Q(0));
    def attempt(qleft,qright,wall,new):
        tr=[]
        for i,j,*_ in m.faces:
            q=qleft if (i,j)==(0,1) else qright if (i,j)==(1,2) else wall if j is None else 0
            tr.append((i,j,(q,0.,0.)))
        return transport(m,old,new,tr,stock)
    rejected=[]
    for params in [(0.125,0.125,0.,old),(.5,0.,0.,old),(0.,0.,.125,old),(.125,0.,0.,old)]:
        try:attempt(*params)
        except ValueError as e:rejected.append(str(e))
        else:raise AssertionError('unsafe receipts accepted')
    assert rejected==['donor budget','donor budget','wall water','water mismatch']
    assert old==((.25,0.,0.),(0.,0.,0.),(.25,0.,0.)) and stock==(Q(1),Q(0),Q(0))
    return rejected

def experiment(cached=False):
    cases=[]
    if cached: meshes=geometry(1,3,1000,set()),geometry(1,3,1000,{(0,1)})
    for args in product((1,-1),map(Q,('1/32','1/16','1/8','1/4')),map(Q,('0','1/4','1/2','3/4','1')),map(Q,('0','1/2','1')),(False,True)):
        if not cached:meshes=geometry(1,3,1000,set()),geometry(1,3,1000,{(0,1)})
        cases.append(case(*meshes,*args))
    return dict(screen='BOUNDED_PRESCRIBED_LEDGER_PASS_HETEROGENEOUS_NONCOMMUTATION',cases=cases,rejections=negative_controls(),summary=dict(cases=len(cases),uniform=sum(not c['hetero'] for c in cases),hetero_noncommuting=sum(any(Q(x) for x in c['delta']) for c in cases),dry_children=sum(c['dry_children'] for c in cases),nonzero_faces=sum(c['nonzero_faces'] for c in cases),water_solid_residual=0))

def cost():
    base=experiment(); assert experiment(True)==base
    pairs=[]
    for i in range(5):
        times={}
        for mode in (False,True) if i%2==0 else (True,False):
            t=time.perf_counter_ns();x=experiment(mode);times[mode]=time.perf_counter_ns()-t;assert x==base
        pairs.append([times[False],times[True]])
    peaks=[]
    for mode in (False,True):
        tracemalloc.start(); x=experiment(mode);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert x==base
    ratios=[b/a for a,b in pairs];med=statistics.median(ratios);wins=sum(r<1 for r in ratios)
    return dict(pairs=pairs,median_ratio=med,wins=wins,peak_bytes=peaks,adopt_opt_in=med<=.95 and wins>=4 and peaks[1]<=1.05*peaks[0])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cost',action='store_true');p.add_argument('--cached',action='store_true');a=p.parse_args();print(json.dumps(cost() if a.cost else experiment(a.cached),sort_keys=True,indent=2))
