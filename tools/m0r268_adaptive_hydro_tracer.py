"""All-wet nonuniform tracer holdouts for the unchanged adaptive hydro bridge."""
from math import fsum
import json
from m0r268_adaptive_hydro import run, need

def science():
    n=32;z=[0.]*n;H=[1.]*16+[.5]*16;u=[0.]*n;rows=[]
    for name,C in [('alternating',[.125 if i%2==0 else .875 for i in range(n)]),('pulse',[.875 if 12<=i<20 else .125 for i in range(n)])]:
        f=run(z,H,u,C,.4,'fine');a=run(z,H,u,C,.4,'adaptive');b=run(z,H,u,C,.4,'adaptive',False);need(a==b,'cache equality')
        for r in (f,a):
            p=r['project'];need(all(v>0 and .125-1e-12<=s/v<=.875+1e-12 for v,q,s in p),'wet tracer range')
        err=[fsum(abs(x[k]-y[k]) for x,y in zip(f['project'],a['project']))/fsum(abs(x[k]) for x in f['project']) for k in (0,2)]
        def summary(r):
            c=[s/v for v,q,s in r['project']];return {**{k:v for k,v in r.items() if k!='project'},'concentration_range':[min(c),max(c)]}
        rows.append(dict(name=name,relative_l1=err,fine=summary(f),adaptive=summary(a)))
    return dict(rows=rows)
if __name__=='__main__':print(json.dumps(science(),sort_keys=True,separators=(',',':')))
