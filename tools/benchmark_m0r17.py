"""Paired local operation benchmark; not full-engine performance."""
import copy,json,statistics,time
from src import land_envelope as e, m0_v19 as r, road_land as land
from src.m0 import digest

def fixture():
    s=r.genesis()
    for i in range(48):
        k=str(i);land.action(s,'alice','build',dict(project_id=k,village='A',plot='r3c2',kind='farm'));land.action(s,'alice','cancel_build',dict(project_id=k))
    land.action(s,'alice','build',dict(project_id='q',village='A',plot='r3c2',kind='farm'))
    return s

def sample(s,full):
    last=None;t=time.perf_counter_ns()
    for _ in range(50):
        q=copy.deepcopy(s);rec=e.publish(q,'alice','cancel_build',dict(project_id='q'),copy_all=full);last=digest([q,rec])
    return (time.perf_counter_ns()-t)/1e6,last
if __name__=='__main__':
    s=fixture();rows=[];hashes=set()
    for i in range(5):
        row={}
        for full in ((True,False) if i%2==0 else (False,True)):
            ms,h=sample(s,full);row['full' if full else 'narrow']=ms;hashes.add(h)
        rows.append(row)
    assert len(hashes)==1
    print(json.dumps(dict(scope='49 projects, 50 cancellation operations including isolated input copies, 5 alternating pairs',samples_ms=rows,median_ms={k:statistics.median(x[k] for x in rows) for k in rows[0]},digest=hashes.pop()),indent=2))
