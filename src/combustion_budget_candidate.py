"""Prescribed synthetic local oxidation and drying budgets, not fire dynamics."""
from src.natural import need, bounded
from src.chemistry_candidate import atoms

FIELDS=('fuel','oxygen','carbon_dioxide','liquid','vapor','chemical','heat','latent')
SPECIES=('CH2O','O2','CO2','H2O','H2O')


def budget(row, direct):
    f,o,c,l,v,e,h,a=(row[k] for k in FIELDS)
    if direct:
        return dict(H=2*(f+l+v),C=f+c,N=0,O=f+2*o+2*c+l+v,P=0,S=0,Fe=0),e+h+a
    return atoms({(str(i),s):n for i,(s,n) in enumerate(zip(SPECIES,(f,o,c,l,v)))}),e+h+a


def step(stocks, requests, dry_cost, release, start, end, *, direct=True):
    need(type(start) is int and type(end) is int and 0<=start<end,'interval')
    bounded(end); bounded(dry_cost); bounded(release)
    need(dry_cost>0 and release>0 and type(direct) is bool,'parameters')
    need(type(stocks) is dict and bool(stocks) and type(requests) is dict and set(stocks)==set(requests),'cells')
    after={}; receipts={}
    for k,r in sorted(stocks.items()):
        need(type(k) is str and bool(k) and type(r) is dict and set(r)==set(FIELDS),'stock schema')
        for n in r.values(): bounded(n)
        q=requests[k];need(type(q) is dict and set(q)=={'dry','oxidize'},'request schema')
        for n in q.values(): bounded(n)
        d=min(q['dry'],r['liquid'],r['heat']//dry_cost)
        b=0 if r['liquid'] else min(q['oxidize'],r['fuel'],r['oxygen'],r['chemical']//release)
        x=dict(fuel=r['fuel']-b,oxygen=r['oxygen']-b,carbon_dioxide=r['carbon_dioxide']+b,
               liquid=r['liquid']-d,vapor=r['vapor']+d+b,chemical=r['chemical']-b*release,
               heat=r['heat']-d*dry_cost+b*release,latent=r['latent']+d*dry_cost)
        for n in x.values(): bounded(n)
        a,z=budget(r,direct),budget(x,direct);need(a==z,'closure')
        after[k]=x;receipts[k]=dict(dried_pmol=d,oxidized_pmol=b,before_atoms=a[0],after_atoms=z[0],energy_nj=a[1])
    return dict(after=after,receipts=receipts,start_ns=start,end_ns=end,scope='PRESCRIBED_NOT_ACTIVATED')
