"""C09/C10 bounded delivery contracts; tokens are separate accounting units."""
from src.natural import need,bounded
from src.m0 import digest
from src import road_land as land
CYCLE=250_000_000; WORK=100_000_000; TRAVEL=500_000_000; CAP=8; MAX_CONTRACTS=64
ACTORS={'A':'alice','B':'bob'}; PLOTS={'A':'r2c2','B':'r2c3'}; INITIAL=20
LIVE=('OFFERED','ACCEPTED'); TRANSIT=('IN_TRANSIT','HELD'); PAID=TRANSIT+('DELIVERED',)

def genesis(): return dict(tokens=dict.fromkeys(ACTORS,INITIAL),contracts={})
def rows(t):return t['contracts'].values()
def reserved_grain(t,k):return sum(r['grain_g'] for r in rows(t) if r['seller']==k and r['status'] in LIVE)
def reserved_tokens(t,k):return sum(r['price'] for r in rows(t) if r['buyer']==k and r['status'] in ('ACCEPTED',)+TRANSIT)
def net_grain(t,k):return sum(r['grain_g']*((r['buyer']==k and r['status']=='DELIVERED')-(r['seller']==k and r['status'] in PAID)) for r in rows(t))
def jobs(t,k,start):return sum(r['seller']==k and r['depart'] is not None and start<=r['depart']<start+CYCLE for r in rows(t))
def cargo(t):return sum(r['grain_g'] for r in rows(t) if r['status'] in TRANSIT)
def blocked(s,r):
    sea=set(s['natural']['sea'])
    return any(PLOTS[r[k]] in sea for k in ('seller','buyer')) or (r.get('route')=='road' and not land.road_access(s['land'],sea))
def id_ok(x):return type(x) is str and 0<len(x)<=80
def number(x,lo=1,hi=10**12):return type(x) is int and lo<=x<=hi

def totals(t):
    """One pass, derived view only; no separately persisted cargo inventory."""
    grain=dict.fromkeys(ACTORS,0); tokens=dict.fromkeys(ACTORS,0); net=dict.fromkeys(ACTORS,0); load=0
    for r in rows(t):
        a,b,q,p,st=r['seller'],r['buyer'],r['grain_g'],r['price'],r['status']
        if st in LIVE: grain[a]+=q
        if st=='ACCEPTED' or st in TRANSIT: tokens[b]+=p
        if st in PAID: net[a]-=q
        if st=='DELIVERED': net[b]+=q
        if st in TRANSIT:load+=q
    return dict(grain=grain,tokens=tokens,net=net,cargo=load)

def reference_totals(t):
    return dict(grain={k:reserved_grain(t,k) for k in ACTORS},tokens={k:reserved_tokens(t,k) for k in ACTORS},net={k:net_grain(t,k) for k in ACTORS},cargo=cargo(t))

def verify(s):
    t=s['trade'];now=s['tick'];v=s['civil']['villages'];need(set(t)=={'tokens','contracts'} and set(t['tokens'])==set(ACTORS),'trade registry')
    need(len(t['contracts'])<=MAX_CONTRACTS,'contract budget')
    expected=dict.fromkeys(ACTORS,INITIAL); work={}
    for k,r in t['contracts'].items():
        need(id_ok(k) and set(r)=={'seller','buyer','grain_g','price','expiry','status','depart','due','holds','route'},'contract fields')
        a,b=r['seller'],r['buyer'];st=r['status'];d=r['depart'];due=r['due'];h=r['holds']
        need(a in ACTORS and b in ACTORS and a!=b and number(r['grain_g'],1,CAP) and number(r['price'],1,2*INITIAL) and number(r['expiry']) and number(h,0),'contract terms')
        need(st in LIVE+TRANSIT+('DELIVERED','WITHDRAWN','EXPIRED'),'contract status')
        if st in LIVE:need(r['expiry']>now,'expired reservation')
        if st in PAID:
            need(r['route'] in ('road','base'),'cargo route');need(number(d,0,now) and d<r['expiry'] and due==d+(CYCLE if r['route']=='road' else TRAVEL)+h*CYCLE,'cargo schedule')
            if r['route']=='road':need(land.ROAD_CELLS<=frozenset(p['plot'] for p in s['land']['projects'].values() if p['kind']=='road' and p['status']=='COMPLETE' and p['finished']<=d),'road at departure')
            key=(a,d//CYCLE);work[key]=work.get(key,0)+1
            if st in TRANSIT:need(due>now and (st=='HELD')==bool(h),'cargo deadline')
            else:
                need(due<=now,'early delivery');expected[a]+=r['price'];expected[b]-=r['price']
        else:need(d is None and due is None and h==0 and r['route'] is None,'unshipped cargo')
    need(all(n<=CYCLE//WORK for n in work.values()),'named labor budget')
    summary=totals(t);need(summary['cargo']<=CAP,'route capacity')
    for k in ACTORS:
        need(type(t['tokens'][k]) is int and t['tokens'][k]==expected[k] and t['tokens'][k]>=summary['tokens'][k]>=0,'token ledger/reservation')
        need(v[k]['grain_g']>=summary['grain'][k]>=0,'grain reservation')
        # Crop work plus completed-cycle loading labor stays within total time.
        completed=sum(n for (a,i),n in work.items() if a==k and i<s['civil']['cycles'])
        need(v[k]['work_ns']+completed*WORK<=v[k]['demography']['adult_cycles']*CYCLE,'joint labor ledger')
    need(sum(x['grain_g'] for x in v.values())+summary['cargo']==16+sum(x['harvest_g']-x['consumed_g'] for x in v.values()),'physical trade ledger')

def action(s,actor,op,a,*,owned_grain=False):
    t=s['trade'];now=s['tick'];v=s['civil']['villages'];k=a.get('contract_id');need(id_ok(k),'contract id');r=t['contracts'].get(k)
    if op=='offer':
        need(set(a)=={'contract_id','seller','buyer','grain_g','price','expiry'},'offer fields');seller,buyer=a['seller'],a['buyer'];q,p,e=a['grain_g'],a['price'],a['expiry']
        need(type(seller) is str and type(buyer) is str and seller in ACTORS and buyer in ACTORS and seller!=buyer and actor==ACTORS[seller],'seller authority')
        need(r is None and len(t['contracts'])<MAX_CONTRACTS,'contract id/budget')
        need(number(q,1,CAP) and number(p,1,2*INITIAL) and number(e,now+1,min(now+4*CYCLE,10**12)),'offer terms/expiry')
        need(v[seller]['grain_g']-reserved_grain(t,seller)>=q,'insufficient unreserved grain')
        r=dict(seller=seller,buyer=buyer,grain_g=q,price=p,expiry=e,status='OFFERED',depart=None,due=None,holds=0,route=None);t['contracts'][k]=r
    else:
        need(set(a)=={'contract_id'} and r is not None,'contract missing/fields');st=r['status'];seller,buyer=r['seller'],r['buyer']
        if op=='accept':
            need(st=='OFFERED' and actor==ACTORS[buyer] and now<r['expiry'],'buyer consent/state')
            need(t['tokens'][buyer]-reserved_tokens(t,buyer)>=r['price'],'insufficient unreserved tokens');r['status']='ACCEPTED'
        elif op=='withdraw':
            need(st in LIVE and actor in (ACTORS[seller],ACTORS[buyer]),'withdraw authority/state');r['status']='WITHDRAWN'
        elif op=='dispatch':
            need(st=='ACCEPTED' and actor==ACTORS[seller] and now<r['expiry'],'dispatch authority/state')
            need(not blocked(s,r),'route flooded');need(cargo(t)+r['grain_g']<=CAP,'route capacity')
            need(jobs(t,seller,now//CYCLE*CYCLE)<CYCLE//WORK,'named labor budget')
            route='road' if land.road_access(s['land'],s['natural']['sea']) else 'base'
            if owned_grain:
                from src import civ_grain
                civ_grain.adjust(v,seller,r['grain_g'],incoming=False)
            else:v[seller]['grain_g']-=r['grain_g']
            r.update(status='IN_TRANSIT',depart=now,due=now+(CYCLE if route=='road' else TRAVEL),route=route)
        else:need(False,'trade operation')
    return dict(module='C09/C10:delivery-v1',contract_id=k,status=r['status'],tick=now,grain_g=r['grain_g'],price=r['price'],due=r['due'],route=r['route'])

def check_interval(s,end):
    for r in rows(s['trade']):
        due=r['expiry'] if r['status'] in LIVE else r['due'] if r['status'] in TRANSIT else None
        need(due is None or due>=end,'split at logistics boundary')

def settle_due(s,end,*,owned_grain=False):
    t=s['trade'];v=s['civil']['villages'];out=[]
    for k,r in sorted(t['contracts'].items()):
        st=r['status']
        if st in LIVE and r['expiry']==end:r['status']='EXPIRED'
        elif st in TRANSIT and r['due']==end:
            if blocked(s,r):r.update(status='HELD',due=end+CYCLE,holds=r['holds']+1)
            else:
                a,b=r['seller'],r['buyer']
                if owned_grain:
                    from src import civ_grain
                    civ_grain.adjust(v,b,r['grain_g'],incoming=True)
                else:v[b]['grain_g']=bounded(v[b]['grain_g']+r['grain_g'])
                t['tokens'][b]-=r['price'];t['tokens'][a]+=r['price'];r['status']='DELIVERED'
        else:continue
        out.append(dict(module='C09/C10:delivery-v1',contract_id=k,tick=end,status=r['status'],grain_g=r['grain_g'],price=r['price'],due=r['due'],route=r['route']))
    return out
