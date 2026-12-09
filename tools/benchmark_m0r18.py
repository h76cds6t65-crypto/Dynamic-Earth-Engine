"""Local paired reference-copy experiment, not full engine."""
import copy,json,statistics,time
from src import m0_v19 as r, road_villages as v, road_natural as hyd, road_land as land, cycle_envelope as e
from src.m0 import digest

def sample(a,mode):
    start=time.perf_counter_ns();last=None
    for _ in range(20):
        b=copy.deepcopy(a)
        rec=v.cycle(*b,owned=True,owned_land=True) if mode=='legacy' else e.publish(*b,full=mode=='full')
        last=digest([b,rec])
    return (time.perf_counter_ns()-start)/1e6,last
if __name__=='__main__':
    s=r.genesis(); hyd.step(s['natural'],0,v.CYCLE,paved=land.paved(s['land']),owned_coast=True,owned_step=True);a=(s['civil'],s['natural'],v.CYCLE,s['trade'],s['land']);rows=[];digests=set()
    for i in range(5):
        row={}
        for mode in (('legacy','full','narrow') if i%2==0 else ('narrow','full','legacy')):
            ms,h=sample(a,mode);row[mode]=ms;digests.add(h)
        rows.append(row)
    assert len(digests)==1
    print(json.dumps(dict(scope='20 repeated isolated genesis deadline cycles per sample; five alternating warm samples',samples_ms=rows,median_ms={k:statistics.median(x[k] for x in rows) for k in rows[0]},digest=digests.pop()),indent=2))
