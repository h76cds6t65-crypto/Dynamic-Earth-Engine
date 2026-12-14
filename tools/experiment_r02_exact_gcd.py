import hashlib,json,pickle,random,statistics,time,tracemalloc
from fractions import Fraction as F
from tools.r02_exact_gcd import Backend,ORIGINAL,MIN_BITS,scoped
from src.r01_matched_flux import prepare
from src.e018_subcycle import extensive
from src.r02_bed_exchange import advance
from tools.experiment_m0r267_e018 import MASKS

def trajectory(gcd,n=8):
    m=prepare(2,3,500,MASKS[1]).mesh
    u=tuple((.2+.02*(i%3),.08,.03*(-1)**i) for i in range(len(m.keys)))
    s=tuple(F(w[0])*F(a)*(i%3+1) for i,(w,a) in enumerate(zip(u,m.areas)))
    x=extensive(m,u,s);b=tuple(F(a)*2 for a in m.areas);digest=hashlib.sha256()
    start=time.perf_counter()
    with scoped(gcd):
        for _ in range(n):
            result=advance(m,x,b,F(1,16000));x,b=result[:2]
            digest.update(pickle.dumps(result,protocol=5))
    return (x,b,digest.hexdigest()),time.perf_counter()-start

def main():
    rng=random.Random(140128);g=Backend();checks=0
    for bits in (1,4095,4096,8192,32768,65536):
        for _ in range(20):
            a=rng.getrandbits(bits);b=rng.getrandbits(bits);k=rng.getrandbits(bits//4+1)
            for v,w in ((a,b),(-a,b),(a*k,b*k),(a,0),(0,0)):
                assert g(v,w)==ORIGINAL(v,w);checks+=1
    samples=[];eligible=0
    def capture(a,b):
        nonlocal eligible
        if min(a.bit_length(),b.bit_length())>=MIN_BITS:
            eligible+=1
            if len(samples)<96:samples.append((a,b))
        return ORIGINAL(a,b)
    ref,t=trajectory(capture);before=g.calls;cand,tc=trajectory(g);assert ref==cand
    trajectory_calls=g.calls-before
    pairs=[];peaks=[]
    def run(f):return tuple(f(a,b) for a,b in samples)
    for i in range(7):
        times={};results={}
        for f in ((ORIGINAL,g) if i%2==0 else (g,ORIGINAL)):
            start=time.perf_counter_ns();results[f]=run(f);times[f]=time.perf_counter_ns()-start
        assert results[ORIGINAL]==results[g];pairs.append([times[ORIGINAL],times[g]])
    for f in (ORIGINAL,g):
        tracemalloc.start();run(f);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    print(json.dumps(dict(scope='offline exact gcd only',integer_controls=checks,windows=8,microsteps=16,exact_full_state_and_receipt_digest=ref[2],max_suspended_denominator_bits=max(v[3].denominator.bit_length() for v in ref[0]),eligible_calls=eligible,backend_calls=trajectory_calls,sample_count=len(samples),reference_seconds=t,candidate_seconds=tc,pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks),sort_keys=True))

if __name__=='__main__':main()
