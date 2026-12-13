"""Reduced display-only workload registered after full repeat timeout."""
import json,time,statistics,tempfile
from pathlib import Path
from src import m0_v19 as rt
from src.e016_camera_observer import Observer
from tools.experiment_m0r251_e047 import sequence
from tools.experiment_m0r265_e016 import FRAME
from tools.experiment_m0r79_global_local import SOURCE

def main():
    with tempfile.TemporaryDirectory() as d:
        w=rt.World(Path(d)/'w.db');states=[w.snapshot()]
        try:
            for i,(actor,op,args) in enumerate(sequence()[:2]):
                w.execute(actor,rt.command('short-'+str(i),i,op,**args),1);states.append(w.snapshot())
        finally:w.close()
    source=SOURCE.read_bytes()
    def run(lazy):
        o=Observer(source,states[0],rt.identity('civil'),FRAME,demand_only=lazy)
        out=tuple(v for s,q in zip(states,(('globe',),(),('plane',))) for v in o.capture(s,q))
        assert o.publications==(2 if lazy else 3)
        return out
    pairs=[]
    for i in range(5):
        t={};out={}
        for lazy in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[lazy]=run(lazy);t[lazy]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    print(json.dumps(dict(queries=2,pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),memory='NOT_RUN'),sort_keys=True))
if __name__=='__main__':main()
