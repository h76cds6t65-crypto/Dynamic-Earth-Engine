"""Matched frozen-flow first-quarter sediment ordering control; no authority."""
import json,sys,time,statistics,tracemalloc
from pathlib import Path
from tools.experiment_m0r261_transport import capture,replay,KG

WINDOW=62_500_000

def source_parts(frame, indexed=True):
    sea=set(frame['sea']);old=frame['susp'];new=frame['r']['eroded_ng'];w=frame['before']
    edges=[m for m in frame['moves'] if m['source'] not in sea and m['destination'] in sea]
    def part(m):
        k=m['source'];q=m['amount_ng'];a=old[k]*q//w[k]
        return a,(old[k]+new[k])*q//w[k]-a
    if indexed:
        parts=[part(m) for m in edges]
    else:
        parts=[part(m) for k in sorted(old) for m in edges if m['source']==k]
    return tuple(sum(v[d] for v in parts) for d in (0,1))

def run(frames,delay):
    b=frames[0]['bed'].copy();s=frames[0]['susp'].copy();total=sum(b.values())+sum(s.values());out=[];exports=0
    for f in frames:
        e=f['r']['eroded_ng'];before=f['before'];after=f['after'];sea=set(f['sea']);postsea=set(f['postsea']);kw=f['kw'];dt=kw['dt_ns'];side=kw['side_mm'];keys=sorted(b)
        assert all(0<=e[k]<=b[k] and (before[k] or not s[k]) for k in keys)
        available={k:s[k]+(0 if delay else e[k]) for k in keys};delta=dict.fromkeys(keys,0);export=0;transfers=[]
        for m in sorted(f['moves'],key=lambda m:(m['source'],m['destination'],m['amount_ng'])):
            a,z,q=m['source'],m['destination'],m['amount_ng']
            if a in sea:continue
            amount=available[a]*q//before[a];delta[a]-=amount
            if z in sea:export+=amount
            else:delta[z]+=amount
            if amount:transfers.append(dict(source=a,destination=z,amount_ng=amount))
        remain={k:available[k]+delta[k]+(e[k] if delay else 0) for k in keys};assert min(remain.values())>=0
        d={k:remain[k] if not after[k] else min(remain[k],remain[k]*10*dt*side**2*10**6//(10**9*after[k])) for k in keys}
        b={k:b[k]-e[k]+d[k] for k in keys};s={k:remain[k]-d[k] for k in keys}
        if not delay:
            assert b==f['b'] and s==f['u'] and d==f['r']['deposited_ng'] and transfers==f['r']['sediment_transfers'] and export==f['r']['sediment_out_ng']
        rex=sum(s[k] for k in postsea)
        for k in postsea:s[k]=0
        if not delay:assert rex==f['rec_export'] and s==f['postsusp']
        exports+=export+rex
        assert min(b.values())>=0 and min(s.values())>=0 and sum(b.values())+sum(s.values())+exports==total
        old,new=source_parts(f);assert old+new==f['r']['sediment_out_ng']
        if delay:old,new=export,0
        assert old+new==export
        out.append(dict(export=export,reconcile=rex,old_source=old,new_source=new,erosion=sum(e.values()),deposited=sum(d.values()),water=sum(m['amount_ng'] for m in f['moves'] if m['mode']=='sea-out'),suspension=sum(s.values())))
    return out

def fixture():
    pin=json.loads(Path('evidence/M0R261-transport-summary.json').read_text());out=[]
    for factor,ref in zip((2,4),pin['replay']):
        frames,result=capture(factor);r=replay(frames);assert r['trajectory_sha256']==ref['trajectory_sha256'] and r['export_ng']==ref['export_ng']
        out.append((factor,frames[:len(frames)//4],r['trajectory_sha256']))
    return out

def science():
    results=[]
    for factor,frames,h in fixture():
        early,late=run(frames,False),run(frames,True);n=WINDOW//frames[0]['kw']['dt_ns'];assert len(frames)==4*n
        windows=[]
        for k in range(0,len(frames),n):
            def summarize(rows):
                a=rows[k:k+n];return {**{key:sum(x[key] for x in a) for key in ('export','reconcile','old_source','new_source','erosion','deposited','water')},'suspension':a[-1]['suspension']}
            a,b=summarize(early),summarize(late);assert a['water']==b['water'] and a['erosion']==b['erosion']
            windows.append(dict(end_ns=(k//n+1)*WINDOW,early=a,delayed=b,order_delta_ng=b['export']+b['reconcile']-a['export']-a['reconcile']))
        results.append(dict(factor=factor,steps=len(frames),trajectory=h,windows=windows,early_export_ng=sum(x['export']+x['reconcile'] for x in early),delayed_export_ng=sum(x['export']+x['reconcile'] for x in late)))
    return dict(results=results,early_gap_ng=results[1]['early_export_ng']-results[0]['early_export_ng'],delayed_gap_ng=results[1]['delayed_export_ng']-results[0]['delayed_export_ng'],scope='matched flow within resolution; no causal full-gap attribution')

def benchmark():
    frames=fixture()[1][1]
    def work(indexed):return tuple(source_parts(f,indexed) for f in frames)
    assert work(0)==work(1);pairs=[]
    for i in range(5):
        t={};o={}
        for k in ((0,1) if i%2==0 else (1,0)):
            start=time.perf_counter_ns();o[k]=work(k);t[k]=time.perf_counter_ns()-start
        assert o[0]==o[1];pairs.append([t[0],t[1]])
    peaks=[]
    for k in (0,1):
        tracemalloc.start();work(k);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks,frames=len(frames))

if __name__=='__main__': print(json.dumps(benchmark() if '--bench' in sys.argv else science(),sort_keys=True))
