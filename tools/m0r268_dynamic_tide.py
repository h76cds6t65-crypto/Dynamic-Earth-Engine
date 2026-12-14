"""Manufactured tidal transport; integer ledger, not a hydrodynamic solver."""
from fractions import Fraction
import json, statistics, sys, time, tracemalloc

SCALE = 2**20
OCEAN = -1

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

class Ledger:
    def __init__(self, w, s, dense):
        self.w, self.s = list(w), list(s)
        self.sea, self.dense = set(), dense
        self.initial = self.total = (sum(w), sum(s))
        self.boundary = [0, 0, 0, 0]  # water in/out, tracer in/out
        self.checks = 0
        self.verify(range(len(w)), True)

    def verify(self, cells, full=False):
        for i in cells:
            require(0 <= self.s[i] <= self.w[i], 'stock/concentration')
            require(i not in self.sea or self.w[i] == 0, 'active sea stock')
            self.checks += 1
        a,b,c,d = self.boundary
        require(self.total == (self.initial[0]+a-b, self.initial[1]+c-d), 'ledger')
        if full:
            require(self.total == (sum(self.w), sum(self.s)), 'full ledger')

    def commit(self, delta, boundary, sea=None):
        dw = ds = 0
        for i,(a,b) in delta.items():
            self.w[i] += a; self.s[i] += b; dw += a; ds += b
        self.total = (self.total[0]+dw, self.total[1]+ds)
        self.boundary = [a+b for a,b in zip(self.boundary,boundary)]
        if sea is not None:
            i, active = sea
            if active: self.sea.add(i)
            else: self.sea.remove(i)
        self.verify(range(len(self.w)) if self.dense else delta, self.dense)

    def land(self, i):
        require(0 <= i < len(self.w) and i not in self.sea, 'inactive cell')

    def flood(self, i, q, m):
        self.land(i); require(q>0 and 0<=m<=q, 'inflow')
        self.commit({i:(q,m)}, [q,0,m,0])

    def seed(self, i, m):
        self.land(i); require(0<=m<=self.w[i]-self.s[i], 'seed')
        self.commit({i:(0,m)}, [0,0,m,0])

    def send(self, i, destinations):
        self.land(i)
        require(destinations and len({j for j,q in destinations})==len(destinations), 'duplicate destination')
        for j,q in destinations:
            require(q>0 and i!=j, 'face')
            if j!=OCEAN: self.land(j)
        W,S=self.w[i],self.s[i]; Q=sum(q for j,q in destinations)
        require(Q<=W, 'overdraw')
        # Allocate floor(S*Q/W) exactly; full drainage has no rounding residue.
        parts=[(j,q,*divmod(S*q,W)) for j,q in destinations]
        moved=S*Q//W; left=moved-sum(p[2] for p in parts)
        winners={p[0] for p in sorted(parts,key=lambda p:(-p[3],p[0]))[:left]}
        d={i:(-Q,-moved)}; boundary=[0,0,0,0]
        for j,q,m,_ in parts:
            m+=int(j in winners)
            if j==OCEAN: boundary[1]+=q; boundary[3]+=m
            else: d[j]=(q,m)
        self.commit(d,boundary)

    def reset(self, i, to_sea):
        require(0<=i<len(self.w) and (i in self.sea)!=to_sea, 'invalid reset')
        w,s=self.w[i],self.s[i]
        self.commit({i:(-w,-s)}, [0,w,0,s], (i,to_sea))

    def event(self, e):
        kind,i,j,q=e
        if kind=='flood': self.flood(i,q,j)
        elif kind=='seed': self.seed(i,q)
        elif kind=='send': self.send(i,[(j,q)])
        else: raise ValueError(kind)

    def finish(self):
        self.verify(range(len(self.w)),True)
        return {'water':self.w,'tracer':self.s,'boundary':self.boundary}

def schedule(n, kind, uniform):
    stages=list(range(0,2*n+1,2))+list(range(2*n-2,-1,-2)) if kind=='gradual' else [0,n//2,n,2*n+4,n+2,1,0]
    previous=[0]*n; seeded=False; result=[]
    for H in stages[1:]:
        target=[max(0,H-(2*i+1))*SCALE for i in range(n)]
        delta=[b-a for a,b in zip(previous,target)]; events=[]
        rise=all(x>=0 for x in delta)
        require(rise or all(x<=0 for x in delta),'mixed tide')
        flux=[abs(sum(delta[i:])) for i in range(n)]
        for i in (range(n) if rise else range(n-1,-1,-1)):
            q=flux[i]
            if not q: continue
            if rise and i==0: events.append(('flood',0,q//4 if uniform else 0,q))
            elif rise: events.append(('send',i-1,i,q))
            else: events.append(('send',i,i-1,q))
        if not uniform and not seeded and any(target):
            i=max(i for i,x in enumerate(target) if x)
            events.append(('seed',i,0,target[i]//4)); seeded=True
        result.append((H,target,events)); previous=target
    return result

def run(n,kind,uniform,dense,reference=False):
    a=Ledger([0]*n,[0]*n,dense)
    w=[0]*n; s=[Fraction(0)]*n; exported=Fraction(0); injected=0
    events=transfers=wet=dry=0; max_error=0.0
    for H,target,ee in schedule(n,kind,uniform):
        for e in ee:
            before=[x>0 for x in a.w]; a.event(e); events+=1
            wet+=sum(not b and x>0 for b,x in zip(before,a.w))
            dry+=sum(b and x==0 for b,x in zip(before,a.w))
            if reference:
                op,i,j,q=e
                if op=='flood': w[i]+=q; s[i]+=j; injected+=j
                elif op=='seed': s[i]+=q; injected+=q
                else:
                    # Analytic donor dilution map, evaluated with exact rational arithmetic.
                    retained=s[i]*Fraction(w[i]-q,w[i]); moved=s[i]-retained
                    s[i]=retained; w[i]-=q; transfers+=1
                    if j==OCEAN: exported+=moved
                    else: w[j]+=q; s[j]+=moved
                require(w==a.w and sum(s)+exported==injected,'reference ledger')
                err=sum(abs(x-y) for x,y in zip(a.s,s))+abs(a.boundary[3]-exported)
                require(err<=2*transfers,'rounding contraction bound')
                max_error=max(max_error,float(err))
            if uniform: require(all(4*x==v for x,v in zip(a.s,a.w)),'C=1/4')
        require(a.w==target,'stage depth')
    end=a.finish(); require(not any(a.w) and not any(a.s),'final dry')
    require(wet==dry and wet>=n,'front counts')
    out={'n':n,'schedule':kind,'uniform':uniform,'events':events,'wet':wet,'dry':dry,**end}
    return out, a.checks, max_error

def controls():
    a=Ledger([7,0,0,0],[5,0,0,0],False)
    a.send(0,[(1,2),(2,2),(3,3)])
    require(a.w==[0,2,2,3] and a.s==[0,2,1,2],'split reference'); a.finish()
    b=Ledger([20,0,8],[5,0,3],False)
    b.reset(0,True); require(b.w==[0,0,8] and b.s==[0,0,3] and b.boundary==[0,20,0,5],'sea reset')
    rejected=0
    def reject(fn):
        nonlocal rejected
        try: fn()
        except ValueError: rejected+=1; return
        raise AssertionError('accepted invalid input')
    reject(lambda:b.send(0,[(1,1)])); reject(lambda:b.reset(0,True))
    reject(lambda:b.flood(1,1,2)); reject(lambda:b.send(2,[(1,9)])); reject(lambda:b.send(2,[(1,1),(1,1)]))
    b.reset(0,False); b.flood(0,12,3); b.send(0,[(1,12)])
    require(b.w==[0,12,8] and b.s==[0,3,3] and b.boundary==[12,20,3,5],'new land')
    b.finish()
    return {'split':a.finish(),'reset':b.finish(),'rejected':rejected}

def science():
    rows=[]
    for n in (8,16,32,64):
        for kind in ('gradual','jumps'):
            for u in (True,False):
                a,dc,error=run(n,kind,u,True,True); b,lc,_=run(n,kind,u,False)
                require(a==b,'dense/local equality')
                rows.append({**a,'dense_checks':dc,'local_checks':lc,'max_reference_L1_units':error})
    return {'scope':'manufactured stepped tide, specified chronological water flux','controls':controls(),'rows':rows}

def cost():
    pairs=[]; peaks=[]
    def work(d): return run(64,'gradual',False,d)[0]
    require(work(True)==work(False),'cost identity')
    for i in range(5):
        times={}; outputs={}
        for d in ((True,False) if i%2==0 else (False,True)):
            t=time.perf_counter_ns(); outputs[d]=work(d); times[d]=time.perf_counter_ns()-t
        require(outputs[True]==outputs[False],'cost equality'); pairs.append([times[True],times[False]])
    for d in (True,False):
        tracemalloc.start(); work(d); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    ratio=statistics.median(b/a for a,b in pairs)
    return {'pairs_ns':pairs,'median_ratio':ratio,'wins':sum(b<a for a,b in pairs),'peaks_bytes':peaks,'fixture_candidate':ratio<=.95 and peaks[1]<=peaks[0]}

if __name__=='__main__':
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
