import copy,json,random,statistics,time,sys
from fractions import Fraction as F
from src.m0 import digest
from src.natural import NS
from src.soil_nutrient_interface import step,BASIS
from src.local_domain_candidate import packet
from tools.experiment_m0r160_water import C,fixture as wf
from tools.experiment_m0r153_soil_aquifer import check as column_reference
from tools.experiment_m0r164_biomass import fixture as bf,forcing as bforce
from tools.experiment_m0r163_aquifer_river import OPEN
from src.staged_biomass_candidate import step as biomass_step
from src.solute_candidate import LAND

def fixture(r=None):
    s,df=wf();s['water']['surface']=1000000;s['column']['config'][3:5]=[0,10000]
    caps={el:dict.fromkeys(LAND,2) for el in ('N','P')}
    if r:
        df=r.randrange(400001);s['water']['soil']=4000000000-10000*df;s['water']['surface']=r.randrange(2000001);s['column']['config'][4]=r.randrange(20001)
    for el in ('N','P'):
        for k in ('surface','soil'):
            cap=r.randrange(5) if r else 2;caps[el][k]=cap
            total=r.randrange(6000001) if r else 3000000;d=min(total,s['water'][k]*cap);s['biomass']['nutrient'][el][k]=[d,total-d]
    return s,df,caps

def force(s,df,caps):return dict(domain=s['domain'],version=s['version'],start=s['tick'],end=s['tick']+NS,pin=digest(s),basis=BASIS,deficit=df,caps=caps)

def check(c,s,f):
    saved=copy.deepcopy((s,f));a=step(c,s,f,minimal=False);assert a==step(c,s,f) and (s,f)==saved
    r=column_reference(packet(c,s)['views']['M153'],a['forcing']);assert r==a['column_receipt'];q=r['ponded']['accepted_ng'];w=s['water'];o=copy.deepcopy(s);o.update(version=s['version']+1,tick=f['end']);o['water']['surface']-=q;o['water']['soil']+=q;o['column'].update(event=r['state']['event'],cumulative=r['state']['cumulative'])
    for el in ('N','P'):
        pools=s['biomass']['nutrient'][el];m=int(F(pools['surface'][0]*q,w['surface'])) if w['surface'] else 0
        assert m<=pools['surface'][0]
        for k,delta in (('surface',-m),('soil',m)):
            total=sum(pools[k])+delta;d=min(total,o['water'][k]*f['caps'][el][k]);o['biomass']['nutrient'][el][k]=[d,total-d]
        assert next(x[3] for x in a['element_receipts'][el]['transfers'] if x[0]=='infiltration')==m
    assert o==a['proposal'] and not any(a['residual'].values()) and a['proposal_pin']==digest(o)
    return a

def science():
    rows=[];rng=random.Random(169)
    def add(c,s,df,caps,label):
        f=force(s,df,caps);a=check(c,s,f);rows.append(dict(label=label,input=s,forcing=f,result=a));return a
    for _ in range(200):add(C,*fixture(rng),'seeded')
    s,df,caps=fixture();a=add(C,s,df,caps,'finite donor solid retention');assert a['proposal']['water']['surface']==0 and a['proposal']['biomass']['nutrient']['N']['surface']==[0,1000000]
    s,df,caps=fixture();s['water']['surface']=0
    for el in ('N','P'):s['biomass']['nutrient'][el]['surface']=[0,3000000]
    a=add(C,s,df,caps,'dry');assert a['column_receipt']['ponded']['accepted_ng']==0
    s,df,caps=fixture();s['water']['soil']=4000000000;a=add(C,s,0,caps,'saturated');assert a['column_receipt']['ponded']['accepted_ng']==0
    s,df,caps=fixture()
    for el in ('N','P'):
        for k in LAND:s['biomass']['nutrient'][el][k]=[0,0]
    add(C,s,df,caps,'zero nutrient')
    s,df=bf();l=s['state']['land'];l['water']['surface']=100000000;l['column']['config'][4]=1;f=bforce(OPEN,s,df);f['growth']={k:dict(request=0,capacity=10) for k in f['growth']};a=biomass_step(OPEN,s,f);l=a['state']['state']['land'];assert a['m160_land_np_reentry_blocked']
    a=add(OPEN.runoff.land,l,df,f['caps'],'actual M164 release-only snapshot hypothesis');assert a['column_receipt']['ponded']['accepted_ng']>0 and any(l['biomass']['nutrient']['N']['soil'])
    return dict(cases=len(rows),wet=sum(x['result']['column_receipt']['ponded']['accepted_ng']>0 for x in rows),nonzero_N=sum(any(t[0]=='infiltration' and t[3]>0 for t in x['result']['element_receipts']['N']['transfers']) for x in rows),nonzero_P=sum(any(t[0]=='infiltration' and t[3]>0 for t in x['result']['element_receipts']['P']['transfers']) for x in rows),records=rows)

def cost():
    rng=random.Random(6169);args=[]
    for _ in range(20):s,df,caps=fixture(rng);args.append((s,force(s,df,caps)))
    ref=[step(C,*a,minimal=False) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [step(C,*a,minimal=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios);return dict(pairs_ns=pairs,calls_per_side=100,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
