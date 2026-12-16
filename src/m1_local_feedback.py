"""C1 fixed-unit local credit subset of C0 numerical reserve.

Credit only actual local removed surface water, suspended mineral and four
carbon carriers; never borrow from a different cell, the pool or another
carrier. Bed/pore-water mass corrections remain nonspendable. Credits of
removed AMR cell IDs are retired (reserve remains). No exact rational credit
history: round eligibility DOWN to 1e-18 SI, leave remainder in reserve.
"""
from fractions import Fraction as F
from src.m1_quantized_payments import Q,floor
from src.m1_bounded_precision import validate_state as validate_reserve,FIELDS
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.r02_carbon_carriers import decode,check
SUB=F(1,10**18)
UNITS=int(Q/SUB)
MODE='local-credit-1e18-v1'

def initial():
    return dict(mode=MODE,credits={},returned=[0,0,0])

def validate(state,keys,reserve):
    if type(state) is not dict or set(state)!={'mode','credits','returned'} or state['mode']!=MODE:raise ValueError('local feedback fields')
    c=state['credits'];t=state['returned']
    if type(c) is not dict or set(c)-set(keys) or type(t) is not list or len(t)!=3 or any(type(v) is not int or not 0<=v<2**63 for v in t):raise ValueError('local feedback coverage')
    for v in c.values():
        if type(v) is not list or len(v)!=6 or not any(v) or any(type(n) is not int or not 0<=n<2**63 for n in v):raise ValueError('local credit units')
    sums=tuple(sum(v[i] for v in c.values()) for i in range(6))
    if any(q>r for q,r in zip((sums[0]*SUB,sums[1]*SUB,sum(sums[2:])*SUB),reserve,strict=True)):raise ValueError('local credits exceed reserve')

def retire(state,keys):
    k=set(keys);old=state['credits']
    return dict(state,credits={a:v for a,v in old.items() if a in k}),{a:v for a,v in old.items() if a not in k}

def apply(out,mesh,projection,excluded,*,inventory_rows):
    old=out['precision_c1'];rs=validate_reserve(out['bounded_precision'])
    validate(old,mesh.keys,rs)
    x=decode(out['stocks']);c=decode(out['carbon']);b=tuple(fraction(r['bed']) for r in out['static']);p=tuple(fraction(r['pore']) for r in out['static'])
    ys=[];cs=[];credits={};rows=[];total=[0]*3
    for k,u,t,bed,pore,row in zip(mesh.keys,x,c,b,p,projection['rows'],strict=True):
        key,dv,db,dp,dc=row
        if key!=k:raise ValueError('local credit identity')
        diffs=(fraction(dv[0]),fraction(dv[3]),*map(fraction,dc))
        prior=old['credits'].get(k,[0]*6)
        earned=[q//SUB for q in diffs];v=[a+n for a,n in zip(prior,earned,strict=True)]
        pay=[0]*6
        # Don't create a wet cell by numerical correction, or alter the
        # prescribed connected-sea reset stage. Keep credits until eligible.
        if k not in excluded:
            if u[0]:
                pay[0]=v[0]//UNITS
                pay[1]=v[1]//UNITS
                pay[2]=v[2]//UNITS
                pay[3]=min(v[3]//UNITS,int((u[3]+pay[1]*Q-t[1])//Q))
            pay[4]=min(v[4]//UNITS,int((bed-t[2])//Q))
            if pore:pay[5]=v[5]//UNITS
        if min(pay)<0:raise ArithmeticError('negative local payment')
        rem=[a-n*UNITS for a,n in zip(v,pay,strict=True)]
        if min(rem)<0:raise ArithmeticError('local overspend')
        if any(rem):credits[k]=rem
        nu=(u[0]+pay[0]*Q,u[1],u[2],u[3]+pay[1]*Q)
        nt=tuple(a+n*Q for a,n in zip(t,pay[2:],strict=True))
        ys.append(nu);cs.append(nt);total[0]+=pay[0];total[1]+=pay[1];total[2]+=sum(pay[2:])
        rows.append((k,prior,earned,pay,rem))
    ys,cs=tuple(ys),tuple(cs);check(cs,ys,b,p)
    before=inventory_rows(x,b,p,c,out.get('regional_open'));after=inventory_rows(ys,b,p,cs,out.get('regional_open'))
    paid=tuple(n*Q for n in total);newreserve=tuple(a-v for a,v in zip(rs,paid,strict=True))
    if any(fraction(after[k])-fraction(before[k])!=v for k,v in zip(FIELDS,paid,strict=True)):raise ArithmeticError('local feedback inventory')
    state=dict(mode=MODE,credits=credits,returned=[a+n for a,n in zip(old['returned'],total,strict=True)])
    validate(state,mesh.keys,newreserve)
    bounded=dict(out['bounded_precision'],reserve=wire(newreserve));validate_reserve(bounded)
    nxt=dict(out,stocks=wire(ys),carbon=wire(cs),precision_c1=state,bounded_precision=bounded)
    return nxt,after,dict(mode=MODE,subunit=wire(SUB),rows=rows,paid=wire(paid),reserve_before=wire(rs),reserve_after=wire(newreserve),excluded=sorted(excluded),returned=state['returned'])
