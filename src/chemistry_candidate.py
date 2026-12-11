"""Offline stoichiometric bookkeeping; prescribed extents/energy, no kinetics."""
from types import MappingProxyType
from src.natural import need, bounded

ELEMENTS=('H','C','N','O','P','S','Fe')
# Fixed neutral species; CH2O is a symbolic carbohydrate unit, not real biomass.
SPECIES=MappingProxyType({'CO2':('gas',(0,1,0,2,0,0,0)), 'H2O':('liquid',(2,0,0,1,0,0,0)),
    'CH2O':('solid',(2,1,0,1,0,0,0)), 'O2':('gas',(0,0,0,2,0,0,0)),
    'CH4':('gas',(4,1,0,0,0,0,0)), 'N2':('gas',(0,0,2,0,0,0,0)),
    'H2':('gas',(2,0,0,0,0,0,0)), 'NH3':('gas',(3,0,1,0,0,0,0)),
    'H3PO4':('liquid',(3,0,0,4,1,0,0)), 'S':('solid',(0,0,0,0,0,1,0)), 'Fe':('solid',(0,0,0,0,0,0,1))})
SPARSE=MappingProxyType({s:tuple((i,n) for i,n in enumerate(v) if n) for s,(_,v) in SPECIES.items()})
OWNERS=('CLM','HYD','GEO','ECO')

def label(x):return type(x) is str and 0<len(x)<=128

def atoms(stocks,sparse=False):
    total=[0]*len(ELEMENTS)
    for (_,s),n in stocks.items():
        row=SPARSE[s] if sparse else enumerate(SPECIES[s][1])
        for i,a in row:total[i]+=a*n
    return dict(zip(ELEMENTS,total))

def recipe(nu):
    need(type(nu) is dict and bool(nu),'recipe schema')
    need(all(s in SPECIES and type(v) is int and v!=0 and abs(v)<=1000 for s,v in nu.items()),'recipe term')
    need(any(v<0 for v in nu.values()) and any(v>0 for v in nu.values()),'two sided recipe')
    need(all(sum(SPECIES[s][1][i]*v for s,v in nu.items())==0 for i in range(len(ELEMENTS))),'unbalanced recipe')

def step(owners,stocks,energy,recipes,events,start,end,*,sparse=False):
    need(type(start) is int and type(end) is int and 0<=start<end,'interval')
    need(type(owners) is dict and bool(owners) and all(label(r) and o in OWNERS for r,o in owners.items()),'owners')
    need(type(stocks) is dict and set(stocks)=={(r,s) for r in owners for s in SPECIES},'species registry')
    need(type(energy) is dict and set(energy)=={(r,k) for r in owners for k in ('external','chemical')},'energy registry')
    for v in (*stocks.values(),*energy.values()):bounded(v)
    need(type(recipes) is dict and all(label(k) for k in recipes),'recipe registry')
    for nu in recipes.values():recipe(nu)
    need(type(events) in (list,tuple),'events')
    inc=dict.fromkeys(stocks,0);out=dict.fromkeys(stocks,0);ei=dict.fromkeys(energy,0);eo=dict.fromkeys(energy,0);seen=set();receipts=[]
    for p in events:
        need(type(p) is dict and label(p.get('id')) and p['id'] not in seen,'event id');seen.add(p['id'])
        if p.get('kind')=='reaction':
            need(set(p)=={'id','kind','reservoir','owner','recipe','extent_pmol','energy_nj'},'reaction schema')
            r=p['reservoir']; name=p['recipe'];need(label(r) and r in owners and p['owner']==owners[r] and label(name) and name in recipes,'reaction owner/recipe')
            x=bounded(p['extent_pmol']);q=p['energy_nj'];need(type(q) is int,'energy type');bounded(abs(q));need(x>0 or q==0,'zero extent energy')
            terms=[]
            for s,v in sorted(recipes[name].items()):
                n=bounded(abs(v)*x);(out if v<0 else inc)[r,s]+=n;terms.append([s,v*x])
            a,b=('external','chemical') if q>=0 else ('chemical','external');eo[r,a]+=abs(q);ei[r,b]+=abs(q)
            receipts.append(dict(id=p['id'],kind='reaction',reservoir=r,recipe=name,extent_pmol=x,terms_pmol=terms,energy_nj=q))
        else:
            need(p.get('kind')=='transfer' and set(p)=={'id','kind','source','target','source_owner','target_owner','species','amount_pmol'},'transfer schema')
            a,b,s=p['source'],p['target'],p['species'];need(label(a) and label(b) and a in owners and b in owners and a!=b and p['source_owner']==owners[a] and p['target_owner']==owners[b] and label(s) and s in SPECIES,'transfer endpoints')
            n=bounded(p['amount_pmol']);out[a,s]+=n;inc[b,s]+=n
            receipts.append(dict(p))
    def finish(before,i,o):
        result={}
        for k,v in sorted(before.items()):
            need(o[k]<=v,'finite start donor');result[k]=bounded(v-o[k]+i[k])
        return result
    after=finish(stocks,inc,out);ea=finish(energy,ei,eo);a,b=atoms(stocks,sparse),atoms(after,sparse)
    need(a==b and sum(energy.values())==sum(ea.values()),'conservation')
    def encode(rows):return [[*k,v] for k,v in sorted(rows.items())]
    return dict(start_ns=start,end_ns=end,events=sorted(receipts,key=lambda r:r['id']),species_before_pmol=encode(stocks),species_after_pmol=encode(after),energy_before_nj=encode(energy),energy_after_nj=encode(ea),elements_before_pmol=a,elements_after_pmol=b,element_residual_pmol={k:b[k]-a[k] for k in a},energy_residual_nj=sum(ea.values())-sum(energy.values()))
