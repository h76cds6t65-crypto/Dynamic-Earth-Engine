"""Read-only bounds on positive-duration water exposure; no inference from snapshots."""
from src.wet_footprint import THRESHOLDS

def need(ok,msg):
    if not ok: raise ValueError(msg)

def summarize(ids,area,density,threshold,binding,start,end,rows,*,indexed=True):
    need(type(ids) is tuple and bool(ids) and all(type(k) is str and k for k in ids) and len(set(ids))==len(ids),'grid')
    need(type(area) is int and area>0 and type(density) is int and density>0 and type(threshold) is int and threshold in THRESHOLDS,'threshold/geometry')
    need(type(binding) is str and bool(binding),'binding')
    need(type(start) is int and type(end) is int and 0<=start<end,'window')
    need(type(rows) in (tuple,list),'rows')
    cells=set(ids);groups={k:[] for k in ids} if indexed else None
    for r in rows:
        need(type(r) in (tuple,list) and len(r)==6,'row shape')
        k,a,b,lo,hi,source=r
        need(type(k) is str and k in cells and source==binding,'support')
        need(all(type(v) is int for v in (a,b,lo,hi)) and start<=a<b<=end and 0<=lo<=hi,'interval/bounds')
        if indexed:groups[k].append((a,b,lo,hi))
    cut=max(1,area*density*1000*threshold); result={}
    for k in sorted(ids):
        spans=sorted(groups[k] if indexed else [(a,b,lo,hi) for key,a,b,lo,hi,_ in rows if key==k])
        totals=dict(wet=0,dry=0,ambiguous=0,missing=0); lower=upper=peaklo=peakhi=0;cursor=start
        def consume(kind,d):
            nonlocal lower,upper,peaklo,peakhi
            if not d:return
            totals[kind]+=d
            lower=lower+d if kind=='wet' else 0
            upper=0 if kind=='dry' else upper+d
            peaklo=max(peaklo,lower);peakhi=max(peakhi,upper)
        for a,b,lo,hi in spans:
            need(a>=cursor,'overlap')
            consume('missing',a-cursor)
            consume('wet' if lo>=cut else 'dry' if hi<cut else 'ambiguous',b-a)
            cursor=b
        consume('missing',end-cursor)
        need(sum(totals.values())==end-start,'coverage')
        result[k]=dict(ns=totals,cumulative=[totals['wet'],end-start-totals['dry']],longest=[peaklo,peakhi],ending=[lower,upper])
    return dict(binding=binding,start_ns=start,end_ns=end,threshold_mm=threshold,cut_ng=cut,cells=result)
