"""Compare duplicate fixture generation vs sharing immutable evidence in two read-only tests."""
import statistics,time
from src.m0 import canonical
from tools.experiment_m0r181_admission import science

def run(shared):
    a=science();b=a if shared else science()
    return (a['cases'],a['commits'],a['stages'],a['rejections'],b['local_hypotheses'],b['positive_hypotheses'],canonical(a)==canonical(b))

def cost():
    ref=run(False);assert run(True)==ref
    pairs=[]
    for i in range(5):
        pair={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();assert run(mode)==ref;pair[str(mode)]=time.perf_counter_ns()-t
        pairs.append(pair)
    ratios=[x['True']/x['False'] for x in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4,scope='two read-only assertions share one freshly generated immutable fixture; not physics or native replay speed')
if __name__=='__main__':print(canonical(cost()))
