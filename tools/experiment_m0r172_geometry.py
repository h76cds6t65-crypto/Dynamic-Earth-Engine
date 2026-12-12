"""Actual new domain committed worlds; independent projection and geometric arithmetic."""
import copy,json,random,statistics,time,sys,tempfile
from pathlib import Path
from fractions import Fraction as F
from dataclasses import replace
from src.m0 import canonical,digest,Rejected
from src.local_domain_candidate import Domain,Contract
from src.staged_runoff_candidate import Binding
from src.aquifer_river_interface import Contact
from src.physical_durable_candidate import World,command
from src.committed_map_candidate import capture,prepare,NODES
from src.synthetic_geometry_candidate import declare,geometry,views,Declaration,NM_PER_MM
from tools.experiment_m0r166_physical_durable import case,dump
from tools.experiment_m0r163_aquifer_river import forcing as wf
from tools.experiment_m0r164_biomass import forcing as bf,independent_totals
from tools.experiment_m0r156_biomass import P,oracle as bio_oracle
from tools.experiment_m0r151_moisture_interface import check as air_reference
from tools.experiment_m0r153_soil_aquifer import check as soil_reference
from src.local_domain_candidate import packet

def reject(fn):
    try:fn()
    except Rejected:return 1
    raise AssertionError('accepted invalid input')

def fixture(i):
    old,s,df=case(i);d=Domain(f'm172-{i}','cart-nm','column','genesis',100)
    c=Contact(Binding(Contract(d),old.runoff.tau_ns,old.runoff.boundary), (False,False) if i==3 else old.enabled)
    s['contact']=c.identity;s['state']['binding']=c.runoff.identity;s['state']['land']['domain']=d.identity
    x=(i-2)*10**7;y=-i*10**6;w=10**7;h=10**7
    g=dict(rect=[x,y,w,h],surface_z=100*NM_PER_MM,points={'land/A':[x+w//4,y+h//4,0],'land/B':[x+w//2,y+h//2,0],'river/inlet':[x+w,y+h//2,0],'river/mouth':[x+w+3*NM_PER_MM,y+h//2,-4*NM_PER_MM]})
    return c,s,df,g

def independent_native(c,s,f,r):
    # Re-evaluate native air and soil references, then direct water routing/contact ledger.
    w=r['water_receipt'] if 'water_receipt' in r else r
    rr=w['runoff_receipt'];lr=rr['land_receipt'];a,b=lr['stages'];land=s['state']['land']
    assert canonical(a['receipt'])==canonical(air_reference(packet(c.runoff.land,land)['views']['M151'],a['forcing']))
    assert canonical(b['receipt'])==canonical(soil_reference(packet(c.runoff.land,lr['intermediate'])['views']['M153'],b['forcing']))
    ex=copy.deepcopy(land['water']);ar=a['receipt'];q=b['receipt']['ponded']['accepted_ng'];cond=ar['regional']['adjustment']['air']['condensed_ng'];rain=ar['rain_ng'];ev=ar['evap_ng'];ex['vapor']+=ev-cond;ex['cloud']+=cond-rain;ex['surface']+=rain-ev-q;ex['soil']+=q
    ff=f['water'] if 'water' in f else f;run=ff['runoff'];ex['surface']-=run['runoff_ng'];rv=copy.deepcopy(s['state']['river']);rv['inlet']+=run['runoff_ng'];m=rv['inlet']*(run['route_end']-run['runoff_end'])//c.runoff.tau_ns;rv['inlet']-=m;rv['mouth']+=m-run['export_ng'];o=copy.deepcopy(s['state']['ocean']);o['upper']['water_ng']+=run['export_ng']
    for k,n in ff['requests'].items():ex[k]-=n;rv['inlet']+=n
    st=w['state']['state'];assert st['land']['water']==ex and st['river']==rv and st['ocean']==o
    if 'biomass_stages' in r:
        l=copy.deepcopy(st['land']);
        for row in r['biomass_stages']:
            native=packet(c.runoff.land,l)['views']['M156'];result,allocation=bio_oracle(native,row['forcing']);assert canonical(row['receipt']['state'])==canonical(result) and row['receipt']['allocation']==allocation
            l['water']['soil']-=sum(allocation.values())*P['water'];l['biomass']={k:result[k] for k in ('nutrient','carbon_pmol','other_ng','cohorts')};l.update(version=row['interval'][3],tick=row['interval'][1])
            if sum(allocation.values()):l['column']['event']=None
        assert canonical(r['state']['state']['land'])==canonical(l)
    assert independent_totals(s['state'])==independent_totals(r['state']['state'])
    assert r['start_pin']==digest(s) and r['end_pin']==digest(r['state'])

def setup(d,i):
    c,s,df,g=fixture(i);decl=declare(c,s,g);path=Path(d)/f'new{i}.db';w=World(path,c,s);identity=w.identity;cur=s;states=[s]
    for j,kind in enumerate(('water','biomass')):
        f=wf(c,cur,df,q=100 if i>=2 else 0,x=50 if i==2 else 0,a=50 if i==2 else 0,b=-20 if i==2 else 0) if kind=='water' else bf(c,cur,df)
        if kind=='biomass' and i%2:f['growth']={k:dict(request=0,capacity=10) for k in f['growth']}
        cmd=command(w,cur,j,str(j),kind,f);r=json.loads(w.execute(cmd))['native'];independent_native(c,cur,f,r);cur=r['state'];states.append(cur);w.checkpoint()
    rows=dump(w);head=digest(cur);w.close();before=path.read_bytes();cap=capture(path,c,s,head);return c,s,g,decl,path,rows,identity,head,cap,states,before

def oracle_geometry(g,area,depth):
    x,y,w,h=g['rect'];poly=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)];twice=sum(a*d-b*c for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]));assert F(twice,2*10**12)==area
    p=g['points'];a=p['river/inlet'];return dict(area_mm2=area,depth_nm=depth,soil_bottom_z_nm=g['surface_z']-depth,distance_squared_nm2={k:sum(F(v-u)**2 for u,v in zip(a,p[k])) for k in ('land/A','land/B','river/mouth')})

def oracle_view(g,s,rect):
    x,y,w,h=rect;a,b,u,v=g['rect'];land=s['state']['land'];stocks={'land/'+k:n for k,n in land['water'].items()}|{'river/'+k:n for k,n in s['state']['river'].items()}|{'ocean/'+k:n['water_ng'] for k,n in s['state']['ocean'].items()}|{'plant/bound':sum(land['biomass']['cohorts'].values())*P['water']}
    overlap=F(max(0,min(x+w,a+u)-max(x,a)))*max(0,min(y+h,b+v)-max(y,b))>0
    known={k for k,p in g['points'].items() if p[0] in range(x,x+w) and p[1] in range(y,y+h)}
    if overlap:known.update(('land/surface','land/soil'))
    unknown=set(stocks)-set(g['points'])-{'land/surface','land/soil'}
    return {k:stocks[k] for k in known},{k:stocks[k] for k in unknown},stocks

def check(d,i):
    c,s,g,decl,path,rows,identity,head,cap,states,before=setup(d,i);p=json.loads(decl.payload);geo=p['geometry'];ref=oracle_geometry(g,100,s['state']['land']['column']['config'][1]);assert all(geo[k]==v for k,v in ref.items());assert geo['distance_squared_nm2']['river/mouth']==25*10**12
    x,y,w,h=g['rect'];rects=([x,y,w,h],[x+w,y,4*NM_PER_MM,h],[x+w//2,y+h//2,1,1],[x-w,y-h,w,h],[x-w,y-h,3*w,3*h])
    requests=tuple((q,r) for q in range(3) for r in rects)+((99,rects[0]),);out=views(decl,cap,identity,head,decl.pin,requests);assert out==views(decl,cap,identity,head,decl.pin,requests,batched=False)
    for (q,rect),v in zip(requests,out):
        if q==99:assert v is None;continue
        st=states[q];expected,unknown,stocks=oracle_view(g,st,rect);assert {a['id']:a['water_ng'] for a in v['rows']}==expected and {a['id']:a['water_ng'] for a in v['unknown']}==unknown
        assert all(a['geometry'] is None for a in v['unknown']);assert v['topology']==[['river/inlet','river/mouth','declared_route'],['land/surface','river/inlet','prescribed_runoff']]+[['land/'+k,'river/inlet','bidirectional_contact'] for k,on in zip(('A','B'),c.enabled) if on]+([['river/mouth','ocean/upper','declared_outlet']] if c.runoff.boundary=='SEA_OUTLET' else []);assert v['state_pin']==digest(st) and (v['version'],v['tick'])==(st['state']['land']['version'],st['state']['land']['tick']);assert sum(stocks.values())==independent_totals(st['state'])['water']
        for a in v['rows']:
            k=a['id'];sh=a['geometry'];assert sh['point_nm']==g['points'][k] if k in g['points'] else sh['rect']==g['rect']
    bad=copy.deepcopy(g);bad['rect'][2]+=1
    badz=copy.deepcopy(g);badz['points']['land/A'][2]=1
    old,old_s,_=case(i)
    other,other_s,_,other_g=fixture((i+1)%4);foreign=declare(other,other_s,other_g)
    rejects=sum(reject(fn) for fn in (lambda:declare(c,s,bad),lambda:declare(c,s,badz),lambda:declare(old,old_s,g),lambda:declare(c,states[1],g),lambda:views(foreign,cap,identity,head,foreign.pin,requests),lambda:views(decl,cap,identity,head,'bad',requests),lambda:views(replace(decl,payload='{}'),cap,identity,head,decl.pin,requests),lambda:views(decl,cap,'foreign',head,decl.pin,requests),lambda:views(decl,cap,identity,'stale',decl.pin,requests),lambda:views(decl,cap,identity,head,decl.pin,((0,[0,0,0,1]),))))
    assert path.read_bytes()==before;w=World(path,c,s);assert dump(w)==rows;w.close();assert path.read_bytes()==before
    return dict(declaration=p,decl_pin=decl.pin,head=head,views=out,rejected=rejects,db_unchanged=True)

def science():
    with tempfile.TemporaryDirectory() as d:records=[check(d,i) for i in range(4)]
    rng=random.Random(172);samples=[]
    for _ in range(200):
        x,y=rng.randrange(-10**8,10**8),rng.randrange(-10**8,10**8);w,h=rng.randrange(2,200)*NM_PER_MM,rng.randrange(2,200)*NM_PER_MM;depth=rng.randrange(1,10**9);z=rng.randrange(-10**8,10**8);a,b=rng.randrange(-100,100),rng.randrange(-100,100)
        g=dict(rect=[x,y,w,h],surface_z=z,points={'land/A':[x,y,a*NM_PER_MM],'land/B':[x+w-1,y+h-1,b*NM_PER_MM],'river/inlet':[x+w,y,0],'river/mouth':[x+w+1,y+2,3]});area=w*h//10**12;r=geometry(g,area,depth,[a,b]);ref=oracle_geometry(g,area,depth);assert all(r[k]==v for k,v in ref.items());samples.append(r)
    return dict(cases=4,commits=8,snapshots=12,stages=56,views=60,missing=4,rejected=sum(r['rejected'] for r in records),geometry_cases=len(samples),db_unchanged=4,records=records,geometry_samples=samples)

def cost():
    with tempfile.TemporaryDirectory() as d:
        c,s,g,decl,path,rows,identity,head,cap,states,before=setup(d,2);x,y,w,h=g['rect'];req=tuple((i%3,[x+i,y,w,h]) for i in range(32));ref=views(decl,cap,identity,head,decl.pin,req,batched=False);pairs=[]
        for i in range(5):
            p={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(8):assert views(decl,cap,identity,head,decl.pin,req,batched=mode)==ref
                p[str(mode)]=time.perf_counter_ns()-t
            pairs.append(p)
        ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(a<1 for a in ratios);return dict(pairs_ns=pairs,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4,calls_per_side=8,requests_per_call=32)
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
