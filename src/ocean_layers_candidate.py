"""Offline W10 ideal two-layer stock exchange; not ocean dynamics or TEOS-10."""
from fractions import Fraction
from src.natural import bounded, need
from src.catchment_exchange import exchange

LAYERS=('upper','lower','river')
FIELDS=('water_ng','salt_ng','heat_nj')

def step(stocks, air_nj, swap_ng, fresh_ng, air_to_upper_nj, start, end, *, integer=True):
    need(type(stocks) is dict and set(stocks)==set(LAYERS),'layers')
    for row in stocks.values():
        need(type(row) is dict and set(row)==set(FIELDS),'stock fields')
        for v in row.values(): bounded(v)
        mass=bounded(row['water_ng']+row['salt_ng'])
        need(mass or not row['heat_nj'],'empty parcel heat')
    need(stocks['river']['salt_ng']==0,'fresh river')
    need(all(stocks[k]['water_ng']+stocks[k]['salt_ng']>0 for k in ('upper','lower')),'wet ocean')
    bounded(air_nj); bounded(swap_ng); bounded(fresh_ng)
    need(type(air_to_upper_nj) is int,'signed heat')
    bounded(abs(air_to_upper_nj))
    edges={k:[] for k in FIELDS}; parcels=[]
    for ident,a,b,m in [('upper_lower','upper','lower',swap_ng),('lower_upper','lower','upper',swap_ng),('river_upper','river','upper',fresh_ng)]:
        row=stocks[a]; total=row['water_ng']+row['salt_ng']; need(m<=total,'solution donor')
        def share(q):
            if not total: return 0
            return (q*m//total) if integer else int(Fraction(q*m,total))
        salt=share(row['salt_ng']); heat=share(row['heat_nj']); water=m-salt
        parcels.append(dict(id=ident,source=a,target=b,solution_ng=m,water_ng=water,salt_ng=salt,heat_nj=heat))
        for k,v in zip(FIELDS,(water,salt,heat)): edges[k].append((ident,a,b,v))
    a,b=('air','upper') if air_to_upper_nj>=0 else ('upper','air')
    edges['heat_nj'].append(('air_upper_heat',a,b,abs(air_to_upper_nj)))
    ledgers={}
    for k in FIELDS:
        initial={a:stocks[a][k] for a in LAYERS}
        if k=='heat_nj': initial['air']=air_nj
        r=exchange(initial,edges[k],start,end)
        ledgers[k]={n.removesuffix('_ng'):v for n,v in r.items() if n!='unit'}
    after={a:{k:ledgers[k]['after'][a] for k in FIELDS} for a in LAYERS}
    for row in after.values():
        total=bounded(row['water_ng']+row['salt_ng']); need(total or not row['heat_nj'],'dry heat after')
    return dict(start_ns=start,end_ns=end,stocks=after,air_nj=ledgers['heat_nj']['after']['air'],parcels=parcels,ledgers=ledgers,scope='IDEAL_STOCKS_NOT_ACTIVATED')
