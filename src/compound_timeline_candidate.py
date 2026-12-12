"""Read-only common-support interval bounds; not hazard causality or loss."""
from src.exposure_time_candidate import need


def summarize(binding, start, end, channels, rows, *, indexed=True):
    need(type(binding) is tuple and len(binding)==5 and all(type(v) is str and v for v in binding),'world/frame/datum/cell/revision')
    need(type(start) is int and type(end) is int and 0<=start<end,'window')
    need(type(channels) is dict and len(channels)>=2,'channels')
    for k,v in channels.items():
        need(type(k) is str and k and type(v) is tuple and len(v)==2 and type(v[0]) is str and v[0] and type(v[1]) is int and v[1]>=0,'unit/threshold')
    groups={k:[] for k in channels}
    for r in rows:
        need(type(r) is tuple and len(r)==7,'row')
        k,b,u,a,z,lo,hi=r
        need(type(k) is str and k in channels and b==binding and u==channels[k][0],'support/unit')
        need(all(type(v) is int for v in (a,z,lo,hi)) and start<=a<z<=end and 0<=lo<=hi,'bounds')
        groups[k].append((a,z,lo,hi))
    peaks={};edges={start,end}
    for k,g in groups.items():
        g.sort();cursor=start
        for a,z,lo,hi in g:
            need(a>=cursor,'overlap');cursor=z;edges.update((a,z))
        top=max((r[3] for r in g),default=None)
        peaks[k]=None if top is None else dict(lower=max(r[2] for r in g),upper=top,upper_supports=[r[:2] for r in g if r[3]==top])
    cuts=sorted(edges);pos=dict.fromkeys(channels,0);out=[];lower=upper=0
    for a,z in zip(cuts,cuts[1:]):
        labels={}
        for k,g in groups.items():
            if indexed:
                i=pos[k]
                while i<len(g) and g[i][1]<=a:i+=1
                pos[k]=i;r=g[i] if i<len(g) and g[i][0]<=a else None
            else:r=next((r for r in g if r[0]<=a and z<=r[1]),None)
            cut=channels[k][1]
            labels[k]='missing' if r is None else 'above' if r[2]>=cut else 'below' if r[3]<cut else 'ambiguous'
        definite=all(v=='above' for v in labels.values());possible=all(v!='below' for v in labels.values())
        lower+=(z-a)*definite;upper+=(z-a)*possible
        out.append((a,z,labels))
    return dict(binding=binding,window=(start,end),channels=channels,intervals=out,joint_ns=(lower,upper),observed_bound_peaks=peaks,scope='SYNTHETIC_BOUNDS_NOT_LOSS')
