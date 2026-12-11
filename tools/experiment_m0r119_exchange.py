import json,random,sys,time,statistics
from src.cross_owner_exchange_candidate import Field,Registry,compile_batch,CANON

FACTORS={'ng':1,'g':10**9,'kg':10**12,'nJ':1,'J':10**9,'pmol':1,'mol':10**12}

def fixture(rng,n=4):
    rows=tuple(Field(f'{q}/{i}', ('CLM','HYD','GEO','ECO')[i%4],q,u,q+'-fixture','box') for q,u in CANON.items() for i in range(n))
    reg=Registry(rows);stocks={r.path:rng.randrange(10**12,10**13) for r in rows};p=[]
    start=rng.randrange(10**9);end=start+rng.randrange(1,10**9);version=rng.randrange(100)
    for q,units in [('water',['ng','g','kg']),('energy',['nJ','J']),('tracer',['pmol','mol'])]:
        for i in range(n):
            a=rows[list(CANON).index(q)*n+i];b=rows[list(CANON).index(q)*n+(i+1)%n];u=rng.choice(units)
            p.append(dict(id=f'{q}/{i}',world='fixture',version=version,start=start,end=end,source=a.path,target=b.path,source_owner=a.owner,target_owner=b.owner,unit=u,amount=rng.randrange(stocks[a.path]//FACTORS[u]+1),support='box'))
    return reg,stocks,p,'fixture',version,start,end

def oracle(args):
    reg,stocks,p,w,v,s,e=args;ledgers={}
    for q,u in CANON.items():
        before={r.path:stocks[r.path] for r in reg.rows if r.quantity==q}; incoming=dict.fromkeys(before,0);outgoing=dict.fromkeys(before,0);transfers=[]
        for x in p:
            if x['source'] not in before:continue
            m=x['amount']*FACTORS[x['unit']];incoming[x['target']]+=m;outgoing[x['source']]+=m;transfers.append([x['id'],x['source'],x['target'],m])
        after={k:x+incoming[k]-outgoing[k] for k,x in before.items()}
        assert all(x>=0 for x in after.values())
        ledgers[q]=dict(unit=u,start_ns=s,end_ns=e,before=before,after=after,incoming=incoming,outgoing=outgoing,transfers=sorted(transfers),residual=sum(after.values())-sum(before.values()))
    return dict(world=w,source_version=v,target_version=v+1,start_ns=s,end_ns=e,ledgers=ledgers)

def science():
    rng=random.Random(119); rows=[]
    for _ in range(200):
        args=fixture(rng);r=compile_batch(*args);assert r==oracle(args)==compile_batch(*args,indexed=False)
        assert r==compile_batch(args[0],dict(reversed(list(args[1].items()))),list(reversed(args[2])),*args[3:]);assert all(x['residual']==0 for x in r['ledgers'].values());rows.append(r)
    return dict(scope='synthetic independent extensive ledgers; no real physics or authority',seeded=rows)

def cost():
    rng=random.Random(119);cases=[fixture(rng,16) for _ in range(500)];pairs=[]
    for i in range(5):
        row={};outputs={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();outputs[mode]=[compile_batch(*a,indexed=mode) for a in cases];row[str(mode)]=time.perf_counter_ns()-t
        assert outputs[True]==outputs[False];pairs.append(row)
    ratios=[x['True']/x['False'] for x in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
