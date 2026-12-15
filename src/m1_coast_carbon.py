"""Passive four-carrier carbon for the native one-microstep coast receipt.

Carbon is a tag on existing carrier mass, not additional mass. Uniform bulk
bed concentration and net pore exchange are explicit bounded closure choices.
Rain and reservoir inflow are carbon-free. No reactions or inter-domain flux.
"""
from fractions import Fraction as F
from src.r02_carbon_carriers import take,decode
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import canonical


def stocks(c):
    return [c['water_ng'],c['susp_ng'],sum(v for _,v in c['active']+c['substrate']),c['pore_ng']]


def check(tags,carrier):
    if len(tags)!=len(carrier) or any(len(t)!=4 or any(type(v) is not F or not 0<=v<=q for v,q in zip(t,s,strict=True)) for t,s in zip(tags,carrier,strict=True)):
        raise ValueError('coastal carbon carrier capacity')


def initial(c,ratios):
    if type(ratios) is not list or len(ratios)!=4:raise ValueError('coastal carbon ratios')
    rr=tuple(fraction(v) for v in ratios)
    if wire(rr)!=ratios or any(not 0<=v<=1 for v in rr):raise ValueError('coastal carbon ratios')
    t=tuple(tuple(q*v for q,v in zip(stocks(a),rr)) for a in c['cells'])
    return dict(ratios=ratios,tags=wire(t),exported=wire(F(0)),initial=wire(sum(map(sum,t))))


def validate(c,state):
    if set(state)!={'ratios','tags','exported','initial'}:raise ValueError('coastal carbon fields')
    t=decode(state['tags']);out=fraction(state['exported']);total=fraction(state['initial'])
    if wire(t)!=state['tags'] or wire(out)!=state['exported'] or wire(total)!=state['initial'] or out<0 or sum(map(sum,t))+out!=total:
        raise ValueError('coastal carbon ledger')
    check(t,[stocks(a) for a in c['cells']])
    return t,out,total


def advance(opening,closing,command_receipt,state):
    tags,exported,total=validate(opening,state)
    effects=command_receipt['effects']
    if len(effects)!=1 or effects[0]['start']!=opening['tick'] or effects[0]['end']!=closing['tick']:
        raise ValueError('coastal carbon requires one native microstep')
    r=effects[0]['receipt'];cells=opening['cells'];n=len(cells)
    s=[stocks(c) for c in cells];delta=[[0]*4 for _ in s];dc=[[F(0)]*4 for _ in s];used=[[0]*4 for _ in s]
    t=[list(v) for v in tags];rows=[];ix={c['id']:i for i,c in enumerate(cells)}
    for name,q,_ in r['rain']:s[ix[name]][0]+=q
    check(t,s)
    def transport(i,j,k,l,q,kind):
        if type(q) is not int or q<0 or not 0<=i<n or not 0<=j<n:raise ValueError('carbon receipt transport')
        used[i][k]+=q
        if used[i][k]>s[i][k]:raise ValueError('carbon aggregate donor budget')
        carbon=take(t[i][k],s[i][k],q)
        delta[i][k]-=q;delta[j][l]+=q;dc[i][k]-=carbon;dc[j][l]+=carbon
        if q:rows.append((kind,i,j,k,l,q,wire(carbon)))
    for face in r['water']:
        q=face['amount_ng'];i,j=face['a'],face['b']
        if q:transport(i if q>0 else j,j if q>0 else i,0,0,abs(q),'water')
    kinds={'E':(2,1),'D':(1,2),'T':(1,1),'B':(2,2)}
    for row in r['solid']:
        if row['kind']=='dry':continue
        k,l=kinds[row['kind']]
        transport(row['i'],row['j'],k,l,row['amount_ng'],row['kind'])
    for i in range(n):
        for k in range(4):s[i][k]+=delta[i][k];t[i][k]+=dc[i][k]
    check(t,s)
    def local(i,k,l,q,kind):
        if not 0<=q<=s[i][k]:raise ValueError('carbon local budget')
        carbon=take(t[i][k],s[i][k],q)
        s[i][k]-=q;s[i][l]+=q;t[i][k]-=carbon;t[i][l]+=carbon
        if q:rows.append((kind,i,i,k,l,q,wire(carbon)))
    coast={ix[v['id']]:v for v in r['coast']['rows']}
    end=[stocks(c) for c in closing['cells']]
    for i in range(n):
        v=coast.get(i,{});p=end[i][3]-v.get('pore_ng',0)
        q=p-s[i][3]
        if q:local(i,0 if q>0 else 3,3 if q>0 else 0,abs(q),'net-pore')
    for row in r['solid']:
        if row['kind']=='dry':
            local(row['i'],1,2,row['amount_ng'],'dry')
    check(t,s)
    paid=F(0)
    for i,v in coast.items():
        for k,q in ((0,v['surface_ng']),(3,v['pore_ng']),(1,-v['solid_out_ng'])):
            if q<0:
                carbon=take(t[i][k],s[i][k],-q);t[i][k]-=carbon;paid+=carbon
                rows.append(('sea-out',i,k,-q,wire(carbon)))
            elif q:rows.append(('carbon-free-sea-in',i,k,q,wire(F(0))))
            s[i][k]+=q
    if s!=end:raise ArithmeticError('coastal carbon carrier receipt closure')
    check(t,s)
    if sum(map(sum,t))+exported+paid!=total:raise ArithmeticError('coastal carbon closure')
    result=dict(state,tags=wire(t),exported=wire(exported+paid))
    validate(closing,result)
    return result,dict(transfers=rows,exported_ng=wire(paid),residual_ng=wire(F(0)))
