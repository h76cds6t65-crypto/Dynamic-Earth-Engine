"""Independent rational oracle, actual M163 prefix and finite exchange."""
import copy,json,random,statistics,sys,time
from fractions import Fraction as F
from src.m0 import digest,Rejected,canonical
from src.natural import NS
from src.local_domain_candidate import Domain,Contract
from src.staged_runoff_candidate import Binding
from src.aquifer_river_interface import Contact
from src.hydraulic_contact_candidate import declare_head,proposal,step
from tools.experiment_m0r172_geometry import fixture as geometry_fixture,independent_native
from tools.experiment_m0r163_aquifer_river import forcing

def fixture(i=0,a=200000000,r=60000000,K=100000,closed=False):
    old,s,df,g=geometry_fixture(i%3);owner=('A','B')[i%2];d=Domain(f'm172-m173-{i%3}','cart-nm','column','genesis',100)
    c=Contact(Binding(Contract(d),old.runoff.tau_ns,old.runoff.boundary),tuple(not closed and k==owner for k in ('A','B')))
    s['contact']=c.identity;s['state']['binding']=c.runoff.identity;l=s['state']['land'];l['domain']=d.identity
    l['column']['config'][5]=[50000000,50000000];l['column']['config'][8]=[2000000000,2000000000];l['water'].update(A=a,B=a);s['state']['river']['inlet']=r*2
    p=dict(owner=owner,K_nm_s=0 if closed else K,area_mm2=1,length_mm=2,river_area_mm2=10,river_bed_mm=0,interface_bottom_mm=0,interface_top_mm=1,river_cap_ng=2000000000)
    decl=declare_head(c,s,g,p);f=forcing(c,s,df);f=dict(pin=f['pin'],declaration=decl.pin,runoff=f['runoff'],end=f['end']);return c,s,g,p,decl,decl.pin,f

def oracle(p,stocks,start,end):
    a,r=stocks;sa,sr=p['storage_ng_mm'];da,dr=p['datum_mm'];k=p['parameters'];h=F(a,sa)+da;z=F(r,sr)+dr
    # Independent SI conversion: mm->m, nm/s->m/s, mm2->m2, kg->ng.
    q=F(k['K_nm_s'],10**9)*F(k['area_mm2'],10**6)*(h-z)/k['length_mm']*1000*10**12*F(end-start,NS)
    # head gradient in mm/mm is dimensionless.
    n=int(q);aa=a-n;rr=r+n;h1=F(aa,sa)+da;z1=F(rr,sr)+dr
    assert (h-z)*(h1-z1)>=0 and abs(h1-z1)<=abs(h-z)
    alpha=F(k['K_nm_s']*k['area_mm2']*(end-start),k['length_mm']*NS)*(F(1,sa)+F(1,sr))
    return n,q,alpha,[h,z],[h1,z1],[aa,rr]

def check(args):
    c,s,g,p,decl,pin,f=args;saved=copy.deepcopy((s,g,p,f));out=step(*args);q=out['proposal'];n=out['native'];ref=oracle(json.loads(decl.payload),q['before_ng'],f['runoff']['end'],f['end']);amount,exact,alpha,h,h1,after=ref
    assert q['request_ng']==amount and F(*q['signed_exact_ng'])==exact and F(*q['alpha'])==alpha and list(map(lambda x:F(*x),q['head_before_mm']))==h and list(map(lambda x:F(*x),q['head_after_mm']))==h1 and q['after_ng']==after
    requests=dict(A=0,B=0);requests[p['owner']]=amount;independent_native(c,s,dict(contact=c.identity,pin=f['pin'],runoff=f['runoff'],end=f['end'],requests=requests),n)
    assert not any(n['residual'].values()) and (s,g,p,f)==saved and out==step(*args,integer=True)
    return out

def reject(fn):
    try:fn()
    except Rejected:return 1
    raise AssertionError('unexpected acceptance')

def science():
    rows=[]
    for i,a,r,K,closed in [(0,200000000,60000000,100000,False),(1,300000000,20000000,100000,False),(2,200000000,40000000,100000,False),(0,200000000,60000000,100000,True)]:
        args=fixture(i,a,r,K,closed);rows.append(dict(input=[args[1],args[2],args[3],args[6]],result=check(args)))
    rng=random.Random(173)
    for i in range(100):
        args=fixture(i,rng.randrange(100000000,1000000000),rng.randrange(20000000,500000000),rng.randrange(1,1000000));rows.append(dict(input=[args[1],args[2],args[3],args[6]],result=check(args)))
    a=fixture();c,s,g,p,d,pin,f=a;payload=json.loads(d.payload);base=rows[0]['result']['proposal']['before_ng'];t=f['runoff']['end'];e=f['end']
    bad=copy.deepcopy(payload);bad['parameters']['K_nm_s']=10**12
    cap=copy.deepcopy(payload);cap['capacity_ng'][0]=base[0]
    # Reverse flow would exceed native aquifer capacity, must reject, not clip.
    rejects=sum(reject(fn) for fn in (lambda:step(c,s,g,p,d,'bad',f),lambda:step(c,s,g,p,d,pin,dict(f,pin='stale')),lambda:step(c,s,g,dict(p,length_mm=3),d,pin,f),lambda:step(c,s,g,p,d,pin,dict(f,declaration='foreign')),lambda:proposal(bad,base,t,e),lambda:proposal(payload,[base[0],0],t,e),lambda:proposal(cap,base,t,e),lambda:proposal(payload,base,t,t),lambda:declare_head(c,s,g,dict(p,area_mm2=0)),lambda:declare_head(c,s,g,dict(p,owner='B'))))
    return dict(cases=len(rows),forward=sum(x['result']['proposal']['request_ng']>0 for x in rows),reverse=sum(x['result']['proposal']['request_ng']<0 for x in rows),zero=sum(x['result']['proposal']['request_ng']==0 for x in rows),rejected=rejects,records=rows)

def cost():
    args=fixture();p=json.loads(args[4].payload);t=args[6]['runoff']['end'];e=args[6]['end'];stocks=[200000000,60000000];ref=proposal(p,stocks,t,e);pairs=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(3000):assert proposal(p,stocks,t,e,integer=mode)==ref
            row[str(mode)]=time.perf_counter_ns()-start
        pairs.append(row)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,calls_per_side=3000,median_ratio=statistics.median(ratios),faster_pairs=sum(r<1 for r in ratios),adopted=False,threshold=.90)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
