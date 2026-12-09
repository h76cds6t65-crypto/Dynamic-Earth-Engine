"""Measure crosswalk only, after regression. No world or PLAY execution."""
import hashlib,json,platform,statistics,time
from pathlib import Path
from src.admission_audit import audit,load_registers,scan_crosswalk,indexed_crosswalk
ROOT=Path(__file__).resolve().parents[1]
def main():
    _,d,_,_=load_registers(ROOT)
    funcs={'scan':scan_crosswalk,'indexed':indexed_crosswalk}
    samples=[]; hashes=[]
    for i in range(5):
        row={}; pair={}
        for name in (('scan','indexed') if i%2==0 else ('indexed','scan')):
            t=time.perf_counter_ns()
            for _ in range(100): result=funcs[name](d)
            row[name+'_ms']=(time.perf_counter_ns()-t)/1e6
            pair[name]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        assert pair['scan']==pair['indexed']; samples.append(row);hashes.append(pair)
    med={name:statistics.median(r[name+'_ms'] for r in samples) for name in funcs}
    assert len({x['scan'] for x in hashes})==1
    report=audit(ROOT)
    report.pop('families')
    print(json.dumps({'audit':report,'python':platform.python_version(),'platform':platform.platform(),'iterations_per_trial':100,'family_count':344,'draft_count':88,'samples':samples,'hashes':hashes,'median_ms':med,'reduction_percent':(1-med['indexed']/med['scan'])*100,'scope':'warm preloaded crosswalk only; no cold/RSS/full-engine measurement or human test'},indent=2))
if __name__=='__main__':main()
