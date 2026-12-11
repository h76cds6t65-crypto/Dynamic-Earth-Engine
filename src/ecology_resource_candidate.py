"""Offline fixed-composition resource ledger; not a biological or chemical rate law."""
from types import MappingProxyType
from src.natural import need, bounded
from src.catchment_exchange import exchange

COMPOSITION=MappingProxyType({'carbon_ng':45,'nitrogen_ng':3,'other_dry_ng':52,'water_ng':200})
STOCK_FIELDS=frozenset(COMPOSITION)|{'live_packets','detritus_packets'}
REQUEST_FIELDS={'growth_packets','capacity_packets','death_packets','release_packets'}

def label(x):return type(x) is str and 0<len(x)<=128

def totals(stocks):
    t={k:sum(row[k]+(row['live_packets']+row['detritus_packets'])*v for row in stocks.values()) for k,v in COMPOSITION.items()}
    t['dry_ng']=t['carbon_ng']+t['nitrogen_ng']+t['other_dry_ng']
    return t

def step(stocks,requests,migrations,world,version,start,end,*,indexed=True):
    need(label(world) and type(version) is int and version>=0,'world/version')
    need(type(start) is int and type(end) is int and 0<=start<end,'interval')
    need(type(indexed) is bool,'mode')
    need(type(stocks) is dict and bool(stocks) and all(label(k) for k in stocks),'habitats')
    need(type(requests) is dict and set(requests)==set(stocks),'requests registry')
    for k,row in stocks.items():
        need(type(row) is dict and set(row)==STOCK_FIELDS,'stock schema')
        for v in row.values():bounded(v)
        req=requests[k];need(type(req) is dict and set(req)==REQUEST_FIELDS,'request schema')
        for v in req.values():bounded(v)
        need(req['release_packets']<=row['detritus_packets'],'finite detritus')
    need(type(migrations) in (list,tuple),'migration list')
    seen=set();migs=[];edges=[];nodes={}
    for k in sorted(stocks):
        row=stocks[k];req=requests[k];nodes['L:'+k]=row['live_packets'];nodes['D:'+k]=row['detritus_packets']
        edges.append(('death:'+k,'L:'+k,'D:'+k,req['death_packets']))
    for row in migrations:
        need(type(row) in (tuple,list) and len(row)==4,'migration row')
        ident,a,b,n=row;need(label(ident) and ident not in seen,'migration id');seen.add(ident)
        need(label(a) and label(b) and a in stocks and b in stocks and a!=b,'migration endpoints');bounded(n)
        migs.append([ident,a,b,n]);edges.append(('migration:'+ident,'L:'+a,'L:'+b,n))
    ledger=exchange(nodes,edges,start,end,indexed=indexed)
    after={};local={}
    for k in sorted(stocks):
        row=stocks[k];q=requests[k];live=row['live_packets']
        caps={x:row[x]//v for x,v in COMPOSITION.items()}
        room=max(0,q['capacity_packets']-live)
        g=min(q['growth_packets'],room,*caps.values()) if live else 0
        release=q['release_packets']
        nxt={x:bounded(row[x]+(release-g)*v) for x,v in COMPOSITION.items()}
        nxt['live_packets']=bounded(ledger['after_ng']['L:'+k]+g)
        nxt['detritus_packets']=bounded(ledger['after_ng']['D:'+k]-release)
        after[k]=nxt
        local[k]=dict(growth_packets=g,unused_growth_request_packets=q['growth_packets']-g,resource_caps_packets=caps,capacity_room_packets=room,death_packets=q['death_packets'],release_packets=release,migration_in_packets=ledger['incoming_ng']['L:'+k],migration_out_packets=ledger['outgoing_ng']['L:'+k]-q['death_packets'])
    a,b=totals(stocks),totals(after);need(a==b,'element/water conservation')
    return dict(world=world,source_version=version,target_version=version+1,start_ns=start,end_ns=end,
                composition_ng_per_packet=dict(COMPOSITION),before={k:dict(stocks[k]) for k in sorted(stocks)},
                requests={k:dict(requests[k]) for k in sorted(stocks)},migrations=sorted(migs),after=after,local=local,
                totals_before_ng=a,totals_after_ng=b,residual_ng={k:b[k]-a[k] for k in a},
                scope='synthetic fixed-composition accounting, no biological kinetics or authority')
