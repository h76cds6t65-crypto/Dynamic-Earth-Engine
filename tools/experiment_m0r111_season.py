import math, json, statistics, time, sys
from src.seasonal_band_candidate import band_means, trajectory, DAY
from tools.experiment_m0r110_solar import rk4

FORCING=((0,1361),(23.44,1361),(-23.44,1361),(23.44,1300),(0,0),(0,1361),(-23.44,1361),(23.44,1300),(0,0),(0,1361),(23.44,1361),(-23.44,1361))
def fixture(n=8,days=12):
    windows=[(i*DAY,(i+1)*DAY,*FORCING[i%12],tuple(.2+.2*j/n+(.1 if i>=6 else 0) for j in range(n))) for i in range(days)]
    return windows,[280+8*j/n for j in range(n)],[2e7+1e7*j/n for j in range(n)]

def direct_band(i,n,d,f):
    delta=math.radians(d); ca,sa=math.cos(delta),math.sin(delta)
    hours=[math.cos(2*math.pi*(j+.5)/2048) for j in range(2048)]
    values=[]
    for k in range(256):
        mu=-1+2*(i+(k+.5)/256)/n; a=mu*sa;b=math.sqrt(max(0,1-mu*mu))*ca
        values.append(math.fsum(max(0,a+b*h) for h in hours)/2048)
    return f*math.fsum(values)/256

def science():
    cases=[]
    for i,d,f in [(0,23.44,1361),(7,-23.44,1361),(0,-23.44,1361),(4,0,1361),(2,23.44,1300),(7,90,1361)]:
        v=band_means(8,64,d,f)[i]; r=direct_band(i,8,d,f);e=abs(v-r);assert e<=.15,(i,d,e)
        cases.append(dict(band=i,delta=d,flux=f,value=v,reference=r,error=e))
    global_rows=[]
    for d,f in sorted(set(FORCING)|{(90,1361)}):
        vals=[math.fsum(band_means(n,64,d,f))/n for n in (8,32)]; es=[abs(v-f/4) for v in vals]
        assert es[-1]<=.01 and es[-1]<=es[0]+1e-12,(d,f,es)
        assert all(abs(a-b)<1e-10 for a,b in zip(band_means(8,64,d,f),reversed(band_means(8,64,-d,f))))
        global_rows.append(dict(delta=d,flux=f,means=vals,errors=es))
    w,t,c=fixture(); ref,_=trajectory(w,t,c); rows,info=trajectory(w,t,c,cached=True);assert rows==ref
    mt=me=mr=0.; sums=[]; rt=list(t)
    for row in rows:
        for i,r in enumerate(row['cells']):
            rt[i],em=rk4(rt[i],r['absorbed_w_m2'],c[i],DAY)
            mt=max(mt,abs(rt[i]-r['end_k']));me=max(me,abs(em-r['outgoing_j_m2']));mr=max(mr,abs(r['residual_j_m2']))
        sums.append(math.fsum(r['residual_j_m2'] for r in row['cells'])/len(t))
    residual=math.fsum(sums)
    assert mt<=1e-8 and me<=.01 and mr<=1e-5 and abs(residual)<=1e-4,(mt,me,mr,residual)
    return dict(scope='prescribed forcing, ideal sphere, uncoupled bands, not real climate',geometry=cases,global_rows=global_rows,trajectory=rows,cache=info,max_temperature_error_k=mt,max_outgoing_error_j_m2=me,max_residual_j_m2=mr,weighted_cumulative_residual_j_m2=residual)

def cost():
    w,t,c=fixture(32,48);pairs=[]
    for i in range(5):
        times={};results={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            k='cached' if cached else 'recompute';now=time.perf_counter_ns();results[k]=trajectory(w,t,c,cached=cached);times[k]=time.perf_counter_ns()-now
        assert results['cached'][0]==results['recompute'][0];pairs.append(times)
    ratios=[p['cached']/p['recompute'] for p in pairs];m=statistics.median(ratios);f=sum(x<1 for x in ratios)
    return dict(scope='32 bands x48 days; complete receipts and geometry/cache build; no I/O or oracle',pairs_ns=pairs,median_paired_ratio=m,faster_pairs=f,adopted=m<=.9 and f>=4,cache=results['cached'][1])
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
