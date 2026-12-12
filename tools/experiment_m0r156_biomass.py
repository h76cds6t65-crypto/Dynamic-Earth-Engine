"""Reproducible bounded M156 science and cost experiment."""
import argparse,copy,json,random,statistics,time
from fractions import Fraction as F
from pathlib import Path
from src.m0 import digest
from src.nutrient_biomass_candidate import step

LAND=('surface','soil','lake','groundwater')
STORES=('cloud','surface','soil','lake','groundwater','vapor')
LINKS=(('rain','cloud','surface'),('infiltration','surface','soil'),('evaporation','surface','vapor'),('runoff','surface','lake'),('recharge','soil','groundwater'))
P={'C':26250,'N':1500,'P':1000,'water':1400,'other':333}

def fixture(r=None):
    w=dict.fromkeys(STORES,0);w['soil']=4200
    s=dict(world='synthetic',support='plot-1',version=0,tick=0,water=w,nutrient={},carbon_pmol=P['C']*10,other_ng=3330,cohorts={'a':1,'b':1})
    f=dict(world=s['world'],support=s['support'],version=0,start=0,end=10**9,rates={x:0 for x,_,_ in LINKS},soil_capacity=100000,energy=0,caps={},local={},growth={k:dict(request=5,capacity=10) for k in s['cohorts']})
    for el in ('N','P'):
        s['nutrient'][el]={**{k:[P[el]*3,0] if k=='soil' else [0,0] for k in LAND},'sorbed':0,'amendment':P[el]*5}
        f['caps'][el]=dict.fromkeys(LAND,20);f['local'][el]=dict(adsorb=0,desorb=0,amend=0)
    if r:
        s['water']={k:r.randrange(0,50000) for k in STORES};s['carbon_pmol']=r.randrange(0,1000000);s['other_ng']=r.randrange(0,20000)
        s['cohorts']={k:r.randrange(0,5) for k in ('a','b','c')};f['growth']={k:dict(request=r.randrange(0,20),capacity=r.randrange(0,20)) for k in s['cohorts']}
        f['end']=r.randrange(1,3000000000);f['rates']={k:r.randrange(0,3000) for k,_,_ in LINKS};f['energy']=r.randrange(0,10000000)
        # M115 rejects aggregate start-stock overdraw rather than scaling requests.
        # Generate admissible random fixtures, retaining an explicit rejection test.
        for k in ('infiltration','evaporation','runoff'):
            f['rates'][k]=min(f['rates'][k],s['water']['surface']*10**9//(3*f['end']))
        for el in ('N','P'):
            f['caps'][el]={k:r.randrange(0,20) for k in LAND};p=s['nutrient'][el]
            for k in LAND:
                v=r.randrange(0,100000);d=min(v,s['water'][k]*f['caps'][el][k]);p[k]=[d,v-d]
            p['sorbed']=r.randrange(0,10000);p['amendment']=r.randrange(0,10000);f['local'][el]={k:r.randrange(0,10000) for k in ('adsorb','desorb','amend')}
    f['pin']=digest(s);return s,f

def repin(s,f):
    f.update(pin=digest(s),version=s['version'],start=s['tick']);return s,f

def oracle(s,f):
    w=s['water'];hw=dict(w);trans={}
    for k,a,b in LINKS:
        q=min(w[a],int(F(f['rates'][k]*(f['end']-f['start']),10**9)))
        if k=='evaporation':q=min(q,f['energy']//2500)
        if k=='infiltration':q=min(q,f['soil_capacity']-w['soil'])
        trans[k]=q;hw[a]-=q;hw[b]+=q
    avail={'C':s['carbon_pmol'],'other':s['other_ng'],'water':w['soil']-trans['recharge']};np={}
    for el in ('N','P'):
        p=s['nutrient'][el];q={k:sum(p[k]) if k in LAND else p[k] for k in p};out=0
        for link,a,b in [('infiltration','surface','soil'),('runoff','surface','lake'),('recharge','soil','groundwater')]:
            x=int(F(p[a][0]*trans[link],w[a])) if w[a] else 0;q[a]-=x;q[b]+=x
            if a=='soil':out+=x
        local=f['local'][el];ads=min(local['adsorb'],p['soil'][0]-out);avail[el]=p['soil'][0]-out-ads
        des=min(local['desorb'],p['sorbed']);amend=min(local['amend'],p['amendment']);q['soil']+=des+amend-ads;q['sorbed']+=ads-des;q['amendment']-=amend;np[el]=q
    allocation={};co={}
    for k in sorted(s['cohorts']):
        n=s['cohorts'][k];r=f['growth'][k];a=min(r['request'],max(0,r['capacity']-n),*(int(F(avail[x],v)) for x,v in P.items())) if n else 0
        allocation[k]=a;co[k]=n+a
        for x,v in P.items():avail[x]-=a*v
    g=sum(allocation.values());hw['soil']-=g*P['water'];endp={}
    for el,q in np.items():
        q['soil']-=g*P[el];endp[el]={}
        for k,v in q.items():
            if k in LAND:
                d=min(v,hw[k]*f['caps'][el][k]);endp[el][k]=[d,v-d]
            else:endp[el][k]=v
    return {**s,'version':s['version']+1,'tick':f['end'],'water':hw,'nutrient':endp,'carbon_pmol':avail['C'],'other_ng':avail['other'],'cohorts':co},allocation

def science():
    cases=[];r=random.Random(156)
    for i in range(200):cases.append((str(i),*fixture(r)))
    for kind in ('competition','dry','no_life','no_P','amend_only'):
        s,f=fixture()
        if kind=='dry':
            s['water']['soil']=0
            for el in ('N','P'):s['nutrient'][el]['soil']=[0,P[el]*3]
        if kind=='no_life':s['cohorts']=dict.fromkeys(s['cohorts'],0)
        if kind in ('no_P','amend_only'):s['nutrient']['P']['soil']=[0,0]
        if kind=='amend_only':f['local']['P']['amend']=P['P']*5
        cases.append((kind,*repin(s,f)))
    s,f=fixture();s['nutrient']['P']['soil']=[0,0];f['local']['P']['amend']=P['P']*5;repin(s,f);after=step(s,f)['state'];f2=copy.deepcopy(f);f2['end']=2*10**9;f2['local']['P']['amend']=0;cases.append(('next_window',*repin(after,f2)))
    rows=[]
    for name,s,f in cases:
        b=copy.deepcopy((s,f));a=step(s,f);z=step(s,f,indexed=True);state,growth=oracle(s,f)
        assert a==z and a['state']==state and a['allocation']==growth and (s,f)==b, name
        assert not any(a['residual'].values())
        for el,m in [('C',12),('N',14),('P',31)]:
            p=a['element_mass_projection'][el];assert F(p['whole_ng'])+F(p['remainder_1000_ng'],1000)==F(a['totals_before'][el]*m,1000)
        rows.append(dict(case=name,state=s,forcing=f,result=a))
    return rows

def cost():
    r=random.Random(6156);fs=[fixture(r) for i in range(50)];rows=[]
    for i in range(5):
        times={};outs={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();o=[step(s,f,indexed=mode) for s,f in fs for _ in range(4)];times[str(mode)]=time.perf_counter_ns()-t;outs[mode]=o
        assert outs[False]==outs[True];rows.append(dict(scan_ns=times['False'],direct_ns=times['True'],ratio=times['True']/times['False']))
    med=statistics.median(x['ratio'] for x in rows);faster=sum(x['ratio']<1 for x in rows);return dict(pairs=rows,median_ratio=med,faster_pairs=faster,adopted=med<=.95 and faster>=4)

def write(path,o):Path(path).write_text(json.dumps(o,sort_keys=True,separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cost',action='store_true');p.add_argument('--output',required=True);a=p.parse_args();write(a.output,cost() if a.cost else science())
