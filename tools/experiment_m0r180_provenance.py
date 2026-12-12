import copy,json,random,statistics,time,sys
from src.m0 import digest,Rejected
from src.nutrient_provenance_candidate import declaration,propose,PATHS
from tools.experiment_m0r169_nutrient import C,fixture,force,check
from src.solute_candidate import LAND

def sample(r=None):
    s,df,caps=fixture(r)
    for el in ('N','P'):
        for k in ('lake','groundwater'):caps[el][k]=0
    f=force(s,df,caps);d=declaration(C,copy.deepcopy(caps),'synthetic-m180',s['version'],s['tick'],f['end'])
    return s,f,d,digest(d)

def checked(args):
    s,f,d,p=args;before=copy.deepcopy(args)
    a=propose(C,*args);assert a==propose(C,*args,ordered=True) and args==before
    assert a['result']==check(C,s,f) # actual M153 independent reference and Fraction phase oracle
    assert not a['authority'] and a['source_pin']==p and a['pool_paths']==[list(x) for x in PATHS]
    return a

def negative():
    cases=[]
    for name in ('bad_pin','changed_cap_unpinned','foreign','stale_version','expired','future','end_outside','unknown_basis','unknown_unit','duplicate_pool','alias_pool','missing_pool','reordered','inactive_cap','forcing_cap','bool_cap','extra_cap','missing_source'):
        s,f,d,p=sample()
        if name=='bad_pin':p='0'*64
        elif name=='changed_cap_unpinned':d['caps']['N']['soil']+=1
        elif name=='foreign':d['domain'][0]='foreign'
        elif name=='stale_version':d['version']+=1
        elif name=='expired':d['end']=s['tick']
        elif name=='future':d['start']=s['tick']+1
        elif name=='end_outside':d['end']=f['end']-1
        elif name=='unknown_basis':d['kind']='field'
        elif name=='unknown_unit':d['unit']='mg/L'
        elif name=='duplicate_pool':d['paths'][1]=d['paths'][0][:]
        elif name=='alias_pool':d['paths'][0]=['N','A','dissolved']
        elif name=='missing_pool':d['paths'].pop()
        elif name=='reordered':d['paths'].reverse()
        elif name=='inactive_cap':d['caps']['N']['lake']=1
        elif name=='forcing_cap':f['caps']['N']['soil']+=1
        elif name=='bool_cap':d['caps']['N']['soil']=True;f['caps']['N']['soil']=True
        elif name=='extra_cap':d['caps']['N']['A']=1
        elif name=='missing_source':del d['source_id']
        if name not in ('bad_pin','changed_cap_unpinned'):p=digest(d)
        before=copy.deepcopy((s,f,d,p));errors=[]
        for mode in (False,True):
            try:propose(C,s,f,d,p,ordered=mode)
            except Rejected as ex:errors.append(str(ex))
            else:raise AssertionError(name)
        assert errors[0]==errors[1] and (s,f,d,p)==before;cases.append(dict(name=name,error=errors[0]))
    return cases

def science():
    rng=random.Random(180);rows=[]
    for args in [sample()]+[sample(rng) for _ in range(200)]:
        a=checked(args);rows.append(dict(input=args,result=a))
    return dict(cases=len(rows),wet=sum(x['result']['result']['column_receipt']['ponded']['accepted_ng']>0 for x in rows),nonzero={el:sum(any(t[0]=='infiltration' and t[3]>0 for t in x['result']['result']['element_receipts'][el]['transfers']) for x in rows) for el in ('N','P')},negative=negative(),records=rows)

def cost():
    rng=random.Random(8180);args=[sample(rng) for _ in range(20)];ref=[propose(C,*a) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [propose(C,*a,ordered=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=100,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
