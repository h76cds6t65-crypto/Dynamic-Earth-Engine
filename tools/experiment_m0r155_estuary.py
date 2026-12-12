"""Independent finite-stock reference and paired full-query cost for M155."""
from fractions import Fraction
import copy,json,random,statistics,time,sys
from src.m0 import digest
from src.river_network_candidate import RiverPlan
from src.estuary_interface_candidate import PreparedOutlet,step,BASIS,FIELDS,CONTEXT

def fixture(seed=0,n=4,water=None,known=None):
    rng=random.Random(seed)
    rows=[(f'n{i}',f'n{i+1}',4) for i in range(n-1)]+[(f'n{n-1}',None,None),('lake',None,None)]
    prior={a:rng.randrange(0,10000) for a,_,_ in rows}
    if water is not None:
        prior[f'n{n-1}']=water;prior[f'n{n-2}']=0
    r=RiverPlan(rows).step(prior,0,2)
    ctx=dict(zip(CONTEXT,('synthetic-estuary','fixed-local','declared-grid','v1','mouth-A','world-ns','river-A','ocean-A')))
    p=PreparedOutlet(rows,prior,r,f'n{n-1}','SEA_OUTLET',ctx)
    v=dict(p.water)[p.outlet]
    river={k:rng.randrange(0,100000) if v else 0 for k in FIELDS[1:]};river['salt_ng']=0
    if known is not None:river={k:known for k in FIELDS[1:]};river['salt_ng']=0
    ocean={a:{k:rng.randrange(1,100000) for k in FIELDS} for a in ('upper','lower')}
    state=dict(context=ctx,route_pin=p.route_pin,tick=2,basis=dict(BASIS),river_known=river,ocean=ocean)
    return rows,prior,r,p,state,digest(state)

def reference(prior,rows,state,outlet,amount):
    # Independent start-stock river routing, then finite direct river/upper transfer.
    water=prior.copy()
    for a,b,tau in rows:
        if b is not None:
            q=int(Fraction(prior[a]*2,tau));water[a]-=q;water[b]+=q
    donor={'water_ng':water[outlet],**state['river_known']}
    den=donor['water_ng']; ocean=copy.deepcopy(state['ocean'])
    transfer={k:(int(Fraction(v*amount,den)) if den else 0) for k,v in donor.items()}
    assert transfer['water_ng']==amount
    error={k:(Fraction(v*amount,den)-transfer[k] if den else Fraction(0)) for k,v in donor.items()}
    assert all(0<=e<1 for e in error.values())
    remaining={k:v-transfer[k] for k,v in donor.items()}
    for k,q in transfer.items():ocean['upper'][k]+=q
    total={k:sum(row[k] for row in state['ocean'].values())+donor[k] for k in FIELDS}
    total['water_ng']+=sum(v for a,v in water.items() if a!=outlet)
    water[outlet]=remaining.pop('water_ng')
    return dict(network_water_ng=water,river_known=remaining,ocean=ocean,transfer=transfer,before_total=total,after_total=total,residual=dict.fromkeys(FIELDS,0)),error

def science():
    records=[]; maximum=Fraction(0)
    cases=[(i,None,None,'random') for i in range(200)]+[(201,100,0,'zero_components'),(202,100,None,'zero_export'),(203,100,None,'full_export'),(204,0,0,'dry'),(205,1,None,'one_quantum')]
    for seed,water,known,mode in cases:
        rows,prior,r,p,state,pin=fixture(seed,water=water,known=known)
        before=digest([rows,prior,r,state]);available=dict(p.water)[p.outlet]
        amount=0 if mode in ('zero_export','dry') else available if mode in ('full_export','one_quantum') else random.Random(seed+314).randrange(available+1)
        if mode=='zero_components':amount=50
        out=p.export(state,pin,amount,2,3);expected,errors=reference(prior,rows,state,p.outlet,amount)
        assert all(out[k]==v for k,v in expected.items())
        assert out==step(rows,prior,r,p.outlet,'SEA_OUTLET',state['context'],state,pin,amount,2,3)
        assert digest([rows,prior,r,state])==before
        maximum=max(maximum,*errors.values());records.append(dict(seed=seed,mode=mode,prior=prior,rows=rows,prior_receipt=r,state=state,amount=amount,result=out,error={k:str(v) for k,v in errors.items()}))
    return records, str(maximum)

def cost():
    rows,prior,r,p,state,pin=fixture(777,n=256);available=dict(p.water)[p.outlet]
    amounts=[available*i//19 for i in range(20)]
    def run(prepared):
        if prepared:
            p=PreparedOutlet(rows,prior,r,'n255','SEA_OUTLET',state['context']);return [p.export(state,pin,a,2,3) for a in amounts]
        return [step(rows,prior,r,'n255','SEA_OUTLET',state['context'],state,pin,a,2,3) for a in amounts]
    assert run(True)==run(False); samples=[]
    for i in range(5):
        times={};outs={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();outs[mode]=run(mode);times[mode]=time.perf_counter_ns()-t
        assert outs[False]==outs[True];samples.append(dict(rebuild_ns=times[False],prepared_ns=times[True],ratio=times[True]/times[False]))
    med=statistics.median(s['ratio'] for s in samples); faster=sum(s['ratio']<1 for s in samples)
    return dict(samples=samples,median_ratio=med,faster_pairs=faster,adopted=med<=.90 and faster>=4,scope='20 independent hypothetical queries; 256 chain nodes plus lake; includes prior-receipt validation and preparation; not engine step speed')

if __name__=='__main__':
    if sys.argv[1:]==['cost']:print(json.dumps(cost(),sort_keys=True))
    else:
        records,m= science();print(json.dumps(dict(records=records,max_rounding=m),sort_keys=True,separators=(',',':')))
