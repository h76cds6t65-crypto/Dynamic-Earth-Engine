import json,math,sys,time,statistics,tracemalloc
from src import globe_local_candidate as geo
from src.e015_selection import Picker
from src.m0 import digest,Rejected
from src.terrain_bundle_candidate import Builder
from tools.experiment_m0r79_global_local import worlds,local,SOURCE,T

def fixtures():
    ws=list(worlds()); before=[(digest(s),digest(n)) for f,i,s,n,r in ws]
    bs=[Builder(s,i,digest(s)) for f,i,s,n,r in ws];pub=geo.Publisher(SOURCE.read_bytes());pin=None
    for step in (0,1):
        states=[s if step==0 else n for f,i,s,n,r in ws]
        entries=[(f,local(b,s,i)) for (f,i,_,_,_),b,s in zip(ws,bs,states)]
        catalog=geo.assemble(pub.source,entries,str(step*T));pin=pub.publish(catalog,pin)
        yield pub,pin,catalog
    assert before==[(digest(s),digest(n)) for f,i,s,n,r in ws]

def science():
    count=rejects=0; maxerr=0.; ids=[]; previous=None
    for pub,pin,catalog in fixtures():
        pick=Picker(pub,pin);current=[]
        if previous:
            old,oldpin,patch,point=previous
            assert old.select(patch,'plane',point,oldpin)[0]==oldpin
            try: Picker(pub,oldpin)
            except Rejected: rejects+=1
            else: raise AssertionError('stale pin')
        for patch,p in sorted(catalog['patches'].items()):
            q=p['projection']; m=p['local']['terrain']['layers']['mesh']['content']; side=m['side_mm']/1000
            for k,item in sorted(q['cells'].items()):
                r,c=map(int,k[1:].split('c'));center=q['vertices'][item['center_vertex']]['enu_m'];current.append(item['id'])
                for dx,dy in ((0,0),(.2,.2),(-.2,-.2)):
                    point=(center[0]+dx*side,center[1]+dy*side,center[2]);xyz=geo.forward(q['frame'],point)
                    a=pick.select(patch,'plane',point,pin);b=pick.select(patch,'globe',xyz,pin)
                    expected=(pin,patch,patch+':'+k,digest(q['identity']),q['binding']['source_hash'],q['binding']['version'],catalog['tick_ns'])
                    assert a[:7]==b[:7]==expected
                    assert (math.floor((m['rows']*side/2-point[1])/side),math.floor((point[0]+m['cols']*side/2)/side))==(r,c)
                    err=math.dist(a[7],b[7]);assert err<=1e-7;maxerr=max(maxerr,err);count+=1
            for view,point,badpin in [('plane',(0,0,0),pin),('plane',(1e6,0,0),pin),('globe',(float('nan'),0,0),pin),('plane',(1,1,1),'wrong'),('bad',(1,1,1),pin)]:
                try: pick.select(patch,view,point,badpin)
                except Rejected: rejects+=1
                else: raise AssertionError((view,point))
            previous=(pick,pin,patch,tuple(center))
        ids.append(current);assert pub.read()[0]==pin and digest(catalog)==pin
    assert ids[0]==ids[1] and len(set(ids[0]))==200
    return dict(selection_pairs=count,max_error_m=maxerr,rejections=rejects,stable_ids=len(ids[0]),snapshots=len(ids))

def benchmark():
    pub,pin,c=next(fixtures());q=c['patches']['civil-dateline']['projection'];points=tuple(q['vertices'][a['center_vertex']]['ecef_m'] for a in q['cells'].values())[:10]
    def direct(): return tuple(Picker(pub,pin).select('civil-dateline','globe',p,pin) for p in points)
    def reuse():
        picker=Picker(pub,pin);return tuple(picker.select('civil-dateline','globe',p,pin) for p in points)
    assert direct()==reuse();pairs=[]
    for i in range(5):
        times={}
        for fn in ((direct,reuse) if i%2==0 else (reuse,direct)):
            start=time.perf_counter_ns();out=fn();times[fn.__name__]=time.perf_counter_ns()-start;assert out==reuse()
        pairs.append([times['direct'],times['reuse']])
    peaks=[]
    for fn in (direct,reuse):
        tracemalloc.start();fn();peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(queries=len(points),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks)

if __name__=='__main__': print(json.dumps(benchmark() if '--bench' in sys.argv else science(),sort_keys=True))
