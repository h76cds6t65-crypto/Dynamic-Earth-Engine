import json,random,statistics,sys,time
from src.chemistry_candidate import step,SPECIES,ELEMENTS
RECIPES={'photo':{'CO2':-1,'H2O':-1,'CH2O':1,'O2':1},'respire':{'CO2':1,'H2O':1,'CH2O':-1,'O2':-1},'combust':{'CH4':-1,'O2':-2,'CO2':1,'H2O':2},'ammonia':{'N2':-1,'H2':-3,'NH3':2}}
# Independent formula data for the oracle (no use of production atom vectors).
FORM={'CO2':{'C':1,'O':2},'H2O':{'H':2,'O':1},'CH2O':{'C':1,'H':2,'O':1},'O2':{'O':2},'CH4':{'C':1,'H':4},'N2':{'N':2},'H2':{'H':2},'NH3':{'N':1,'H':3},'H3PO4':{'H':3,'P':1,'O':4},'S':{'S':1},'Fe':{'Fe':1}}
def reaction(id,r,o,name,x,q):return dict(id=id,kind='reaction',reservoir=r,owner=o,recipe=name,extent_pmol=x,energy_nj=q)
def transfer(id,a,b,o,s,n):return dict(id=id,kind='transfer',source=a,target=b,source_owner=o[a],target_owner=o[b],species=s,amount_pmol=n)
def fixture(rng,n=4):
    o={str(i):('CLM','HYD','GEO','ECO')[i%4] for i in range(n)};s={(r,k):rng.randrange(10000,20000) for r in o for k in FORM};e={(r,k):10000 for r in o for k in ('external','chemical')};p=[]
    for i,r in enumerate(o):
        for name in RECIPES:
            x=rng.randrange(100);q=rng.randrange(-100,101);p.append(reaction(r+'/'+name,r,o[r],name,x,q if x else 0))
        p.append(transfer(r+'/transfer',r,str((i+1)%n),o,rng.choice(list(FORM)),rng.randrange(100)))
    rng.shuffle(p);return o,s,e,RECIPES,p,0,1000000000

def oracle(args,r):
    o,s,e,rs,ps,a,b=args;after=s.copy();energy=e.copy()
    for p in ps:
        if p['kind']=='reaction':
            k=p['reservoir'];x=p['extent_pmol'];q=p['energy_nj']
            for sp,v in rs[p['recipe']].items():after[k,sp]+=x*v
            energy[k,'external']-=q;energy[k,'chemical']+=q
        else:
            after[p['source'],p['species']]-=p['amount_pmol'];after[p['target'],p['species']]+=p['amount_pmol']
    def totals(x):return {el:sum(m*FORM[sp].get(el,0) for (_,sp),m in x.items()) for el in ELEMENTS}
    assert r['species_after_pmol']==[[*k,v] for k,v in sorted(after.items())];assert r['energy_after_nj']==[[*k,v] for k,v in sorted(energy.items())]
    assert r['elements_before_pmol']==totals(s)==totals(after)==r['elements_after_pmol'];assert not any(r['element_residual_pmol'].values()) and r['energy_residual_nj']==0

def check(args):
    r=step(*args);oracle(args,r);assert r==step(*args,sparse=True);assert r==step(*args[:4],list(reversed(args[4])),*args[5:]);return r

def science():
    rng=random.Random(122);rows=[check(fixture(rng)) for _ in range(200)]
    o={'air':'CLM','land':'ECO'};s={(r,k):0 for r in o for k in FORM};s['land','CO2']=10;s['land','H2O']=10;e={(r,k):100 for r in o for k in ('external','chemical')}
    p=check((o,s,e,RECIPES,[reaction('p','land','ECO','photo',10,30)],0,1));s2={(a,b):v for a,b,v in p['species_after_pmol']};e2={(a,b):v for a,b,v in p['energy_after_nj']};q=check((o,s2,e2,RECIPES,[reaction('r','land','ECO','respire',10,-30)],1,2));assert q['species_after_pmol']==p['species_before_pmol'] and q['energy_after_nj']==p['energy_before_nj']
    s={(r,k):0 for r in o for k in FORM};s['land','CH4']=7;s['land','O2']=14;s['land','H3PO4']=5;s['land','S']=3;s['land','Fe']=4
    combustion=check((o,s,e,RECIPES,[reaction('c','land','ECO','combust',7,-21),transfer('p','land','air',o,'H3PO4',5),transfer('s','land','air',o,'S',3),transfer('f','land','air',o,'Fe',4)],0,1))
    end={(a,b):v for a,b,v in combustion['species_after_pmol']};assert end['land','CO2']==7 and end['land','H2O']==14 and end['land','O2']==0 and end['air','H3PO4']==5 and end['air','S']==3 and end['air','Fe']==4
    return dict(seeded=rows,reversal=[p,q],combustion=combustion,scope='prescribed neutral species and synthetic energy, not kinetics or real biomass')

def cost():
    rng=random.Random(122);cases=[fixture(rng,8) for _ in range(500)];pairs=[]
    for i in range(5):
        row={};out={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();out[mode]=[step(*a,sparse=mode) for a in cases];row[str(mode)]=time.perf_counter_ns()-t
        assert out[True]==out[False];pairs.append(row)
    ratios=[x['True']/x['False'] for x in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
