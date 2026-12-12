import json,random,statistics,time,sys
from src.scheduler_receipt_candidate import initial,step,replay_queries
from tools.experiment_m0r119_exchange import fixture,oracle,FACTORS


def command(s,tx,end,packets):
    return dict(id=tx,world=s.world,registry_pin=s.registry_pin,version=s.version,start=s.tick,end=end,state_pin=s.pin,packets=packets)


def chain(rng,n=3):
    reg,stocks,p,world,version,start,end=fixture(rng)
    s=initial(reg,world,version,start,stocks,tuple(start+i for i in range(1,n+1)))
    rows=[];commands=[];receipts=[];template=p
    for i in range(n):
        p=[dict(x,id=f'{i}/{x["id"]}',version=s.version,start=s.tick,end=s.tick+1,amount=rng.randrange(dict(s.stocks)[x['source']]//FACTORS[x['unit']]+1)) for x in template]
        c=command(s,str(i),s.tick+1,p);expected=oracle((reg,dict(s.stocks),p,world,s.version,s.tick,s.tick+1))
        old=s;s,r=step(reg,s,c);assert json.loads(r)['receipt']==expected
        assert dict(s.stocks)=={k:v for l in expected['ledgers'].values() for k,v in l['after'].items()}
        assert (s.version,s.tick)==(old.version+1,old.tick+1)
        commands.append(c);receipts.append(r);rows.append(dict(command=c,receipt=json.loads(r)))
    pin=s.pin
    for c,r in zip(commands,receipts):assert step(reg,s,c)==(s,r)
    assert s.pin==pin and replay_queries(s,[c['id'] for c in commands]+['missing'],indexed=True)==tuple(receipts)+ (None,)
    return reg,s,rows


def science():
    rng=random.Random(148);rows=[chain(rng)[2] for _ in range(100)]
    return dict(cases=len(rows),windows=sum(map(len,rows)),transfers=sum(len(r['command']['packets']) for c in rows for r in c),rows=rows)


def cost():
    _,s,_=chain(random.Random(149),200);keys=[str(i%200) for i in range(400)]+['missing']*40
    ref=replay_queries(s,keys,indexed=False);pairs=[];cold=[]
    for i in range(5):
        for target,queries,repeat in [(pairs,keys,20),(cold,['199'],20)]:
            p={};expect=ref if target is pairs else replay_queries(s,queries,indexed=False)
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(repeat):assert replay_queries(s,queries,indexed=mode)==expect
                p[str(mode)]=time.perf_counter_ns()-t
            target.append(p)
    ratios=[p['True']/p['False'] for p in pairs]
    return dict(pairs_ns=pairs,cold_ns=cold,median_ratio=statistics.median(ratios),cold_ratio=statistics.median(p['True']/p['False'] for p in cold),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
