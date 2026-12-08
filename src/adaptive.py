"""M1e bounded step-doubling controller for the original synthetic M1d law."""
from copy import deepcopy
from src import sediment as base, natural as n
from src.m0 import digest
NS=base.NS
POLICY={'id':'m1e-step-double-v1','water_ng':5*10**12,'suspended_ng':2*10**12,'bed_ng':2*10**12,'export_ng':2*10**12,'bed_mm':2,'max_depth':10,'max_trials':2047}

def genesis():
    s=base.genesis(); s['integration_policy']=dict(POLICY); return s

def verify(s,tick):
    n.need(s.get('integration_policy')==POLICY,'integration policy mismatch'); base.verify(s,tick)

def change(s,tick,level):
    verify(s,tick); return base.change(s,tick,level)

def indicator(a,b):
    def diff(k):return max(abs(a[k][x]-b[k][x]) for x in a[k])
    return dict(water_ng=diff('water_ng'),suspended_ng=diff('suspended_ng'),bed_ng=diff('bed_solid_ng'),export_ng=abs(a['sediment_out_ng']-b['sediment_out_ng']),bed_mm=diff('elevation_mm'),topology_equal=a['sea']==b['sea'])

def acceptable(e):return e['topology_equal'] and all(e[k]<=POLICY[k] for k in ('water_ng','suspended_ng','bed_ng','export_ng','bed_mm'))

def step(s,start,end,*,_reuse=True):
    verify(s,start); n.need(type(end-start) is int and 0<end-start<=NS,'natural step bound')
    trials=0; rejected=0; accepted=[]
    def solve(initial,a,b,depth,known_coarse=None):
        nonlocal trials,rejected
        trials+=1; n.need(trials<=POLICY['max_trials'],'adaptive trial budget')
        mid=(a+b)//2; n.need(a<mid<b,'adaptive minimum interval')
        if known_coarse is None:
            coarse=deepcopy(initial); base.step(coarse,a,b)
        else: coarse=known_coarse
        fine=deepcopy(initial); r1=base.step(fine,a,mid); first=deepcopy(fine) if _reuse else None; r2=base.step(fine,mid,b)
        err=indicator(coarse,fine)
        if acceptable(err):
            accepted.append(dict(start=a,end=b,indicator=err,substeps=[r1,r2])); return fine
        rejected+=1; n.need(depth<POLICY['max_depth'],'adaptive tolerance unresolved')
        left=solve(initial,a,mid,depth+1,first)
        return solve(left,mid,b,depth+1)
    result=solve(s,start,end,0); verify(result,end)
    # Publication happens only after every interval passed.
    s.clear(); s.update(result)
    return dict(status='APPLIED',module=POLICY['id'],start=start,end=end,trials=trials,rejected=rejected,accepted=accepted,state_hash=digest(s))
