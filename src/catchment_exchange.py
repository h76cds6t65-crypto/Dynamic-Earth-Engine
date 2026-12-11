"""Offline fixed control-volume exchange; requests are prescribed, not a flow law."""
from src.natural import need, bounded


def rain_mass_ng(area_mm2, depth_um):
    need(type(area_mm2) is int and area_mm2 > 0, 'catchment area')
    bounded(depth_um)
    # 1 mm² * 1 μm = 10^-12 m³; freshwater 1000 kg/m³ = 1000 ng.
    return bounded(area_mm2 * depth_um * 1000)


def validate(stocks, edges, start, end):
    need(type(start) is int and type(end) is int and 0 <= start < end, 'interval')
    need(type(stocks) is dict and bool(stocks), 'stocks')
    need(all(type(k) is str and k for k in stocks), 'store id')
    for v in stocks.values(): bounded(v)
    need(type(edges) in (tuple,list), 'edges')
    seen=set()
    for row in edges:
        need(type(row) in (tuple,list) and len(row)==4, 'edge row')
        k,a,b,m=row
        need(type(k) is str and k and k not in seen, 'edge id')
        need(type(a) is str and type(b) is str and a in stocks and b in stocks and a!=b, 'endpoint')
        bounded(m);seen.add(k)


def exchange(stocks, edges, start, end, *, indexed=True):
    validate(stocks,edges,start,end)
    if indexed:
        incoming=dict.fromkeys(stocks,0); outgoing=dict.fromkeys(stocks,0)
        for _,a,b,m in edges:
            outgoing[a]+=m; incoming[b]+=m
    else:
        incoming={k:sum(m for _,a,b,m in edges if b==k) for k in stocks}
        outgoing={k:sum(m for _,a,b,m in edges if a==k) for k in stocks}
    after={}
    for k in sorted(stocks):
        need(outgoing[k]<=stocks[k],'finite donor')
        after[k]=bounded(stocks[k]-outgoing[k]+incoming[k])
    need(sum(after.values())==sum(stocks.values()),'water conservation')
    return dict(start_ns=start,end_ns=end,unit='ng',before_ng=dict(sorted(stocks.items())),after_ng=after,
                incoming_ng=dict(sorted(incoming.items())),outgoing_ng=dict(sorted(outgoing.items())),
                transfers=[list(row) for row in sorted(edges)],residual_ng=sum(after.values())-sum(stocks.values()))
