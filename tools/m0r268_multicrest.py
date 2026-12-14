"""Offline exact multi-crest allocation; not a momentum update or physical flow law."""
from fractions import Fraction as F
from collections import defaultdict
import json, random, statistics, sys, time, tracemalloc
from src.swe_topography_candidate import face


def need(v, msg):
    if not v:
        raise ValueError(msg)


def groups(bed, H, req):
    need(bool(bed) and all(type(z) is int for z in bed), 'bed')
    need(isinstance(H, (int, F)), 'head')
    H = F(H)
    by = defaultdict(list); ids = set()
    for i, s, q in req:
        need(type(i) is int and i not in ids and type(s) is int, 'face id/sill')
        need(isinstance(q, (int, F)) and q >= 0, 'request')
        ids.add(i)
        if q:
            by[s].append((i, F(q)))
    volume = sum((max(H-z, 0) for z in bed), F(0))
    rows = []
    for s, r in sorted(by.items(), reverse=True):
        cap = max(F(0), volume-sum(max(s-z, 0) for z in bed))
        rows.append((s, cap, sum(q for _, q in r), sorted(r)))
    return volume, rows, ids


def allocate(bed, H, req, fast):
    volume, rows, ids = groups(bed, H, req)
    result = dict.fromkeys(ids, F(0))
    if fast:
        stack = []; prev = F(0)
        for j, (_, cap, demand, _) in enumerate(rows):
            stack.append([j,j,cap-prev,demand]); prev=cap
            while len(stack)>1 and stack[-2][2]*stack[-1][3]>stack[-1][2]*stack[-2][3]:
                a,b=stack[-2:]; stack[-2:]=[[a[0],b[1],a[2]+b[2],a[3]+b[3]]]
        blocks = [(a,b,min(F(1),c/d)) for a,b,c,d in stack]
    else:
        blocks=[]; i=0; spent=F(0)
        while i<len(rows):
            d=F(0); ratio=F(1); end=len(rows)-1
            for j in range(i,len(rows)):
                d+=rows[j][2]; r=(rows[j][1]-spent)/d
                if r<ratio: ratio,end=r,j
            blocks.append((i,end,ratio))
            spent+=ratio*sum(rows[j][2] for j in range(i,end+1)); i=end+1
    for a,b,r in blocks:
        for j in range(a,b+1):
            for i,q in rows[j][3]: result[i]=q*r
    return result


def certificate(bed,H,req,out):
    V,rows,ids=groups(bed,H,req)
    need(set(out)==ids and all(0<=out[i]<=q for i,s,q in req), 'bounds')
    need(sum(out.values())<=V, 'total')
    prefix=[]; saturated=[]; used=F(0); checks=0
    for s,cap,_,r in rows:
        prefix.extend((i,q) for i,q in r); used+=sum(out[i] for i,q in r)
        need(used<=cap,'nested cap'); checks+=1
        if used==cap: saturated.append(tuple(prefix))
    for i,s,q in req:
        if out[i]<q:
            need(any(any(j==i for j,_ in p) and all(out[j]*q<=out[i]*d for j,d in p) for p in saturated),'fairness certificate')
            checks+=1
    return checks


def exchange(beds,H,S,requests):
    V=[groups(b,h,[])[0] for b,h in zip(beds,H)]
    need(len(V)==len(S) and all(0<=s<=v for s,v in zip(S,V)), 'stock')
    by=defaultdict(list); targets={}; seen=set()
    for i,a,b,s,q in requests:
        need(i not in seen and 0<=a<len(V) and 0<=b<len(V) and a!=b,'route')
        seen.add(i); by[a].append((i,s,q)); targets[i]=b
    W=V[:]; M=S[:]; receipts=[]; checks=0
    for a,r in sorted(by.items()):
        out=allocate(beds[a],H[a],r,True)
        checks+=certificate(beds[a],H[a],r,out)
        for i,q in sorted(out.items()):
            b=targets[i]; m=q*S[a]/V[a] if V[a] else F(0)
            W[a]-=q; W[b]+=q; M[a]-=m; M[b]+=m; receipts.append((i,a,b,q,m))
    need(sum(W)==sum(V) and sum(M)==sum(S) and all(0<=m<=w for m,w in zip(M,W)),'ledger')
    return W,M,receipts,checks


def science():
    rng=random.Random(268); checks=limited=faces=0; cases=[]
    manual=[([0],10,[(0,8,6),(1,0,6)],[2,6]),([0],10,[(0,6,8),(1,0,8)],[4,6]),([0],10,[(0,5,4),(1,5,6)],[2,3]),([0],2,[(0,3,9),(1,0,1)],[0,1]),([0],0,[(0,0,2)],[0]),([0,2],5,[(0,0,1),(1,3,1)],[1,1])]
    for b,h,r,e in manual:
        out=allocate(b,h,r,True); need([out[i] for i,s,q in r]==e,'hand oracle'); checks+=certificate(b,h,r,out)
        need(out==allocate(b,h,r,False),'manual scan'); cases.append([str(out[i]) for i,s,q in r])
    for k in range(240):
        b=[rng.randint(-3,8) for _ in range(rng.randint(1,16))]; h=rng.randint(-3,14)
        r=[(i,rng.randint(-4,15),F(rng.randint(0,120),rng.randint(1,8))) for i in range(rng.randint(1,32))]
        a=allocate(b,h,r,False); v=allocate(b,h,r,True); need(a==v,'reference equality')
        checks+=certificate(b,h,r,v); faces+=len(r); limited+=sum(v[i]<q for i,s,q in r)
        rng.shuffle(r); before=repr((b,h,r))
        need(v==allocate(b,h,r,True) and repr((b,h,r))==before,'permutation/immutability')
    # Simultaneous incoming water cannot fund outgoing flow from a dry cell.
    beds=[[0],[0],[0],[0]]; H=[10,0,3,0]; S=[F(5),F(0),F(3,4),F(0)]
    routes=[(0,0,1,8,6),(1,0,3,0,8),(2,2,0,0,4),(3,1,2,0,5)]
    before=repr((beds,H,S,routes))
    w,m,rc,c=exchange(beds,H,S,routes); checks+=c
    need(repr((beds,H,S,routes))==before,'input immutability')
    need(w==[3,2,0,8] and m==[F(3,4),1,0,4],'simultaneous oracle')
    # Historical numerical face: supplied resting heads, crest-reconstructed depth.
    # Only raw mass requests are used; no momentum update or stable timestep claim.
    raw=[]
    for i,s in enumerate([8,0]):
        d=10-s; mass,_,_=face((float(d),0.),(0.,0.),float(s),float(s),9.81)
        raw.append((i,s,F(mass)))
    actual=[]
    for dt in (F(1,1000),F(10)):
        r=[(i,s,q*dt) for i,s,q in raw]; a=allocate([0],10,r,True)
        checks+=certificate([0],10,r,a); need(a==allocate([0],10,r,False),'face reference')
        ww,mm,rr,c=exchange([[0],[0],[0]],[10,0,0],[F(3),F(0),F(0)],[(i,0,i+1,s,q) for i,s,q in r]); checks+=c
        actual.append({'dt':str(dt),'requests':[str(q) for i,s,q in r],'accepted':[str(a[i]) for i,s,q in r],'water':list(map(str,ww)),'tracer':list(map(str,mm))})
    need(all(F(q)==F(a) for q,a in zip(actual[0]['requests'],actual[0]['accepted'])) and any(F(q)>F(a) for q,a in zip(actual[1]['requests'],actual[1]['accepted'])),'face stress')
    # Ridge and common head give zero mass on reconstructed sections.
    need(face((0.,0.),(0.,0.),8.,8.,9.81)[0]==0 and face((2.,0.),(2.,0.),8.,8.,9.81)[0]==0,'rest face')
    rejected=0
    for fn in [lambda:allocate([],1,[],True),lambda:allocate([0],1,[(0,0,-1)],True),lambda:allocate([0],1,[(0,0,1),(0,1,2)],True),lambda:exchange([[0],[0]],[1,0],[2,0],[]),lambda:allocate([0],float('nan'),[],True)]:
        try: fn()
        except ValueError: rejected+=1
        else: raise AssertionError('invalid accepted')
    return dict(manual=cases,random_cases=240,faces=faces,limited=limited,certificate_checks=checks,rejected=rejected,simultaneous={'water':list(map(str,w)),'tracer':list(map(str,m)),'receipts':[[i,a,b,str(q),str(s)] for i,a,b,q,s in rc]},actual=actual)


def cost():
    r=[(i,127-i,128-i) for i in range(128)]; pairs=[]; peaks=[]
    def work(f): return allocate([0],128,r,f)
    need(work(False)==work(True),'cost equality')
    for i in range(5):
        t={}; out={}
        for f in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns(); out[f]=work(f); t[f]=time.perf_counter_ns()-start
        need(out[False]==out[True],'cost equality'); pairs.append([t[False],t[True]])
    for f in (False,True):
        tracemalloc.start(); work(f); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks)

if __name__=='__main__':
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
