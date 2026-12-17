"""Integer-ng solid carbon at the R02 physical remap boundary, opt-in only.

Physical carrier masses in R02 are exact kg fractions; carbon tags are ng.
No new geometry or hydrodynamic solver, no I32 native support change.
"""
from fractions import Fraction as F
from src.r02_epoch_morph import MorphModel, unpack, support
from src.r02_epoch_remap import groups
from src.r02_epoch_ledger import pin
from src.r02_carbon_carriers import take

NG = 10**12


def integer_partition(tag, capacities):
    """Exact parent total; floor child capacity, stable largest remainder.

    capacities: mapping of unique support key to exact carrier capacity in ng.
    Reject unrepresentable saturated partitions; never borrow another parent.
    """
    if type(tag) is not int or tag < 0 or not capacities or any(
        type(k) is not str or type(v) is not F or v < 0 for k,v in capacities.items()
    ): raise ValueError('integer carbon remap domain')
    total=sum(capacities.values(),F(0)); cap={k:int(v) for k,v in capacities.items()}
    if tag>sum(cap.values()): raise ValueError('integer child capacity')
    raw={k:take(F(tag),total,v) for k,v in capacities.items()}
    out={k:int(v) for k,v in raw.items()}
    left=tag-sum(out.values())
    for k in sorted(out,key=lambda k:(-(raw[k]-out[k]),k)):
        if left and out[k]<cap[k]: out[k]+=1;left-=1
    # Fractional capacity may make some ideal largest-remainder slots unavailable.
    # Pay remaining units only from unused representable capacity, stable order.
    for k in sorted(out):
        n=min(left,cap[k]-out[k]);out[k]+=n;left-=n
    if left or sum(out.values())!=tag or any(not 0<=v<=cap[k] for k,v in out.items()):
        raise ArithmeticError('integer partition closure')
    return out


def carrier_map(state):
    pair,m,x,b,p,d=unpack(state)
    return pair,m,{k:(bed*NG,row[3]*NG) for k,bed,row in zip(m.keys,b,x,strict=True)}


def check(tags,mass):
    if type(tags) is not dict or tags.keys()!=mass.keys(): raise ValueError('carbon support')
    for k,row in tags.items():
        if type(row) is not list or len(row)!=2 or any(type(v) is not int or not 0<=v<=c for v,c in zip(row,mass[k],strict=True)):
            raise ValueError('carbon capacity')


def remap(state,tags,request):
    """Compute real R02 remap first, then atomic parent-local integer tag remap.

    Returns new physical state, new tags, receipt. Input never mutated. No
    advance operation: native I32 coast and R02 evolving tag bridge are future.
    """
    pair,m,mass=carrier_map(state);check(tags,mass)
    new,physical_receipt=MorphModel()(state,'remap',request)
    dest,n,capacity=carrier_map(new)
    if new['tick']!=state['tick'] or new['epoch']!=state['epoch']+1:
        raise ArithmeticError('remap clock')
    a=groups(support(pair)[0],True);z=groups(support(dest)[0],True)
    if a.keys()!=z.keys(): raise ValueError('parent identity')
    out={}; rows=[]
    for owner,keys in a.items():
        target=z[owner]
        before=[sum(mass[k][j] for k in keys) for j in range(2)]
        after=[sum(capacity[k][j] for k in target) for j in range(2)]
        if before!=after: raise ArithmeticError('parent carrier conservation')
        tag=[sum(tags[k][j] for k in keys) for j in range(2)]
        if keys==target:
            if any(mass[k]!=capacity[k] for k in keys): raise ArithmeticError('unchanged carrier')
            out.update({k:tags[k][:] for k in keys});continue
        payments=[integer_partition(tag[j],{k:capacity[k][j] for k in target}) for j in range(2)]
        out.update({k:[v[k] for v in payments] for k in target})
        if [sum(out[k][j] for k in target) for j in range(2)]!=tag: raise ArithmeticError('parent carbon conservation')
        rows.append(dict(parent=owner,source=list(keys),target=list(target),carbon_ng=tag))
    check(out,capacity)
    if [sum(v[j] for v in tags.values()) for j in range(2)]!=[sum(v[j] for v in out.values()) for j in range(2)]:
        raise ArithmeticError('world carbon conservation')
    return new,out,dict(opening=pin(state),closing=pin(new),physical=physical_receipt,parents=rows)
