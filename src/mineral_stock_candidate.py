"""Synthetic finite ore packets; trusted receipt, not mining or actor authority."""
from fractions import Fraction
from src.natural import bounded, need
from src.catchment_exchange import exchange

COMP={'Fe':40,'O':30,'Si':30}

def validate(s):
    need(type(s) is dict and set(s)=={'total','recoverable','surveyed'},'stock schema')
    a,b,c=s['total'],s['recoverable'],s['surveyed'];bounded(a);bounded(b)
    bounded(a*100);need(b<=a,'recoverable subset')
    if c is not None:bounded(c);need(c<=b,'surveyed subset')

def survey(s,n):
    validate(s);v=dict(s,surveyed=n);validate(v);return v

def view(deposit,s):
    validate(s);need(type(deposit) is str and bool(deposit),'deposit')
    return dict(deposit=deposit,known_ore_ng=None if s['surveyed'] is None else s['surveyed']*100)

def step(s,requests,ppm,start,end,*,integer=True):
    validate(s);bounded(ppm);need(ppm<=10**6,'recovery ppm')
    need(type(integer) is bool and type(requests) in (list,tuple),'requests')
    seen=set();clean=[]
    for row in requests:
        need(type(row) in (list,tuple) and len(row)==2,'row')
        k,n=row;need(type(k) is str and bool(k) and k not in seen,'request id');seen.add(k);bounded(n);clean.append((k,n))
    left=s['surveyed'] or 0;rows=[];edges=[]
    for k,n in sorted(clean):
        q=min(left,n);left-=q;edges.append((k,'ore','mill',q))
        fe=q*COMP['Fe'];p=fe*ppm//10**6 if integer else int(Fraction(fe*ppm,10**6))
        rows.append(dict(id=k,requested_packets=n,granted_packets=q,concentrate_ng={'Fe':p,'O':0,'Si':0},tailings_ng={'Fe':fe-p,'O':q*30,'Si':q*30}))
    rec=exchange({'ore':s['recoverable'],'mill':0},edges,start,end);used=rec['after_ng']['mill']
    after=dict(total=s['total']-used,recoverable=rec['after_ng']['ore'],surveyed=None if s['surveyed'] is None else left);validate(after)
    residual={e:after['total']*v+sum(r['concentrate_ng'][e]+r['tailings_ng'][e] for r in rows)-s['total']*v for e,v in COMP.items()}
    need(not any(residual.values()),'element balance')
    return dict(start_ns=start,end_ns=end,before=dict(s),after=after,rows=rows,residual_ng=residual,mass_residual_ng=sum(residual.values()),scope='SYNTHETIC_TRUSTED_NOT_ACTIVATED')
