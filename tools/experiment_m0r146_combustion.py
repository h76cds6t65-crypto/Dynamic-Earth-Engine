import json,random,statistics,time,sys
from src.combustion_budget_candidate import step,FIELDS
from src.chemistry_candidate import step as chemistry,SPECIES


def fixture(rng,n=8):
    s={str(i):dict(zip(FIELDS,(rng.randrange(100) for _ in FIELDS))) for i in range(n)}
    for r in s.values():
        if rng.randrange(2):r['liquid']=0
    q={k:dict(dry=rng.randrange(100),oxidize=rng.randrange(100)) for k in s}
    return s,q,3,5,0,1


def check(a):
    s,q,d,h,t,u=a;g=step(*a,direct=False);assert g==step(*a,direct=True)
    for k,r in s.items():
        x=g['after'][k];w=min(q[k]['dry'],r['liquid'],r['heat']//d);b=0 if r['liquid'] else min(q[k]['oxidize'],r['fuel'],r['oxygen'],r['chemical']//h)
        expected=[r['fuel']-b,r['oxygen']-b,r['carbon_dioxide']+b,r['liquid']-w,r['vapor']+w+b,r['chemical']-h*b,r['heat']-d*w+h*b,r['latent']+d*w]
        assert list(x.values())==expected and min(expected)>=0
        # Independent existing balanced reaction ledger, phases collapsed for H2O.
        z={('a',v):0 for v in SPECIES};z.update({('a','CH2O'):r['fuel'],('a','O2'):r['oxygen'],('a','CO2'):r['carbon_dioxide'],('a','H2O'):r['liquid']+r['vapor']})
        c=chemistry({'a':'ECO'},z,{('a','external'):r['heat'],('a','chemical'):r['chemical']},{'oxidation':{'CH2O':-1,'O2':-1,'CO2':1,'H2O':1}},[dict(id='a',kind='reaction',reservoir='a',owner='ECO',recipe='oxidation',extent_pmol=b,energy_nj=-h*b)],t,u)
        zz={v:n for _,v,n in c['species_after_pmol']};assert [zz[v] for v in ('CH2O','O2','CO2','H2O')]==[x['fuel'],x['oxygen'],x['carbon_dioxide'],x['liquid']+x['vapor']]
        assert g['receipts'][k]['before_atoms']==c['elements_before_pmol']==c['elements_after_pmol']
        assert sum(r[v] for v in FIELDS[-3:])==sum(x[v] for v in FIELDS[-3:])
    return g


def explicit():
    s={'a':dict(zip(FIELDS,(10,10,0,4,0,50,12,0))),'empty':dict.fromkeys(FIELDS,0)}
    return s,{k:dict(dry=100,oxidize=100) for k in s},3,5,0,1


def science():
    rng=random.Random(146);args=[fixture(rng) for _ in range(200)];rows=[]
    a=explicit();r=check(a);assert r['receipts']['a']['dried_pmol']==4 and r['receipts']['a']['oxidized_pmol']==0
    b=(r['after'],a[1],3,5,1,2);r2=check(b);assert r2['after']['a']==dict(zip(FIELDS,(0,0,10,0,14,0,50,12)))
    for v in args+[a,b]:rows.append(dict(inputs=v,result=check(v)))
    return dict(cases=len(rows),cells=sum(len(a['inputs'][0]) for a in rows),rows=rows)


def cost():
    a=fixture(random.Random(147),32);ref=step(*a,direct=False);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(200):assert step(*a,direct=mode)==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
