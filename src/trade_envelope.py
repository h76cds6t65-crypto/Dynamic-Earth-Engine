"""Bounded trusted-host trade publication; no new stock or persistent schema."""
from src import road_logistics as trade, road_land as land
from src.natural import need, bounded
from src.m0 import canonical


def _stage(s):
    t=s['trade']; v=s['civil']['villages']
    # Current contract records consist only of scalar fields.
    return dict(tick=s['tick'], natural=s['natural'], land=s['land'],
                trade=dict(tokens=t['tokens'].copy(), contracts={k:r.copy() for k,r in t['contracts'].items()}),
                civil=dict(villages={k:dict(grain_g=r['grain_g']) for k,r in v.items()}))


def _expected(s):
    t=s['trade']; return t['contracts'].copy(),t['tokens'].copy(),{k:r['grain_g'] for k,r in s['civil']['villages'].items()}


def _receipt(k,r,tick):
    return dict(module='C09/C10:delivery-v1',contract_id=k,status=r['status'],tick=tick,
                grain_g=r['grain_g'],price=r['price'],due=r['due'],route=r['route'])


def _publish(s, staged, contracts, tokens, grain):
    actual=staged['trade']; v=staged['civil']['villages']; old=s['trade']; oldv=s['civil']['villages']
    # Exact shape/type matters (bool is an int subclass in Python).
    need(canonical(actual)==canonical(dict(contracts=contracts,tokens=tokens)), 'trade envelope contract/token delta')
    need(canonical(v)==canonical({k:dict(grain_g=q) for k,q in grain.items()}), 'trade envelope CIV delta')
    for q in (*tokens.values(),*grain.values()): bounded(q)
    need(sum(tokens.values())==sum(old['tokens'].values()),'trade envelope token conservation')
    need(sum(grain.values())+trade.cargo(actual)==sum(r['grain_g'] for r in oldv.values())+trade.cargo(old), 'trade envelope grain conservation')
    # Coordinator-private dictionary, all checks precede publication.
    s['trade']=actual
    for k,q in grain.items():oldv[k]['grain_g']=q


def action(s,actor,op,args):
    staged=_stage(s); receipt=trade.action(staged,actor,op,args,owned_grain=True)
    contracts,tokens,grain=_expected(s); k=args['contract_id']; now=s['tick']
    if op=='offer':
        r={x:args[x] for x in ('seller','buyer','grain_g','price','expiry')}
        r.update(status='OFFERED',depart=None,due=None,holds=0,route=None)
    else:
        r=contracts[k].copy()
        if op=='accept':r['status']='ACCEPTED'
        elif op=='withdraw':r['status']='WITHDRAWN'
        elif op=='dispatch':
            route='road' if land.road_access(s['land'],s['natural']['sea']) else 'base'
            grain[r['seller']]-=r['grain_g']
            r.update(status='IN_TRANSIT',depart=now,due=now+(trade.CYCLE if route=='road' else trade.TRAVEL),route=route)
        else:need(False,'trade envelope operation')
    contracts[k]=r
    need(canonical(receipt)==canonical(_receipt(k,r,now)), 'trade envelope receipt')
    _publish(s,staged,contracts,tokens,grain)
    return receipt


def _due(r,end):
    return ((r['status'] in trade.LIVE and r['expiry']==end) or
            (r['status'] in trade.TRANSIT and r['due']==end))


def settle_due(s,end,*,fast=True):
    # No mutation is expected when no contract is due. Skip staging in that case.
    if fast and not any(_due(r,end) for r in s['trade']['contracts'].values()):return []
    staged=_stage(s); receipts=trade.settle_due(staged,end,owned_grain=True)
    contracts,tokens,grain=_expected(s); expected=[]
    for k,prior in sorted(contracts.items()):
        if not _due(prior,end):continue
        r=prior.copy()
        if r['status'] in trade.LIVE:r['status']='EXPIRED'
        elif trade.blocked(s,r):r.update(status='HELD',due=end+trade.CYCLE,holds=r['holds']+1)
        else:
            a,b=r['seller'],r['buyer'];grain[b]+=r['grain_g'];tokens[b]-=r['price'];tokens[a]+=r['price'];r['status']='DELIVERED'
        contracts[k]=r;expected.append(_receipt(k,r,end))
    need(canonical(receipts)==canonical(expected), 'trade envelope receipts')
    _publish(s,staged,contracts,tokens,grain)
    return receipts
