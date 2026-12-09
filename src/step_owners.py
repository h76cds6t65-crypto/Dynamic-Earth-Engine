"""Trusted, bounded fixed-step owner publication; not a security boundary."""
from functools import lru_cache
from src import natural as n, rate_sediment
from src.coast_owners import _field

@lru_cache(maxsize=3)
def contract(cells):
    return tuple((f'{key}/{k}', owner, unit) for k in cells for key,owner,unit in (
        ('water_ng','HYD','ng'),('suspended_ng','HYD','ng'),('bed_solid_ng','GEO','ng'),('elevation_mm','GEO','mm'))) + tuple((k,'HYD','ng') for k in ('rain_in_ng','sea_in_ng','sea_out_ng','sediment_out_ng'))

def _contracts(s,g,cached):
    reg=s['config']['registry']
    for key,owner,unit in (contract if cached else contract.__wrapped__)(g[0]): _field(reg,key,owner,unit)
    for k in g[0]:
        row=reg.get('rain_rate_ng_m2_s/'+k)
        n.need(type(row) is dict and len(row)==4 and row.get('owner')=='CLM' and row.get('unit')=='ng/m2/s' and row.get('mutable') is False and row.get('frame')=='local-static','CLM rain contract')

def _clock(s,start,end,g):
    n.need(type(start) is int and type(end) is int and type(s['solver_tick']) is int and s['solver_tick']==start and 0<end-start<=g[-1],'solver clock ownership')
    return end

def _hyd(s,g,dt,before,relax,paved):
    f=s['config']; w,ins,outs,moves,rounded=relax(s['elevation_mm'],before,s['sea'],dt,f['rows'],f['cols'],f['side_mm'],paved=paved)
    return w,ins,outs,moves,rounded

def _solid(s,g,dt,before,w,moves):
    return rate_sediment.transport(s['bed_solid_ng'],s['suspended_ng'],before,w,moves,s['sea'],side_mm=s['config']['side_mm'],dt_ns=dt,faces=g[2])

def publish(s,start,end,g,relax,elevations,*,paved=frozenset(),cached=True):
    """Publish only after contracts and receipts are checked; caller owns outer rollback.
    The existing transport kernel validates individual water faces and per-cell water balance.
    This adapter rechecks receipt-derived stock deltas; it does not authenticate callers.
    """
    tick=_clock(s,start,end,g); _contracts(s,g,cached)
    f=s['config'];dt=end-start; cells=set(g[0]);sea=set(s['sea']);land=cells-sea
    n.need(type(f['rain_rate_ng_m2_s']) is int and f['rain_rate_ng_m2_s']==10*n.NS,'prescribed CLM rain rate')
    rain,rem=divmod(10*dt*f['area_mm2'],10**6)
    before={k:n.bounded(v+(rain if k in land else 0)) for k,v in s['water_ng'].items()}
    w,ins,outs,moves,rounded=_hyd(s,g,dt,before,relax,paved)
    n.need(type(w) is dict and set(w)==cells,'HYD water support')
    for v in w.values():n.bounded(v)
    n.bounded(ins);n.bounded(outs);n.bounded(rounded)
    n.need(sum(w.values())==sum(before.values())+ins-outs,'HYD water ledger')
    n.need(sum(m['amount_ng'] for m in moves if m['mode']=='sea-in')==ins and sum(m['amount_ng'] for m in moves if m['mode']=='sea-out')==outs,'HYD boundary receipt')
    bed,sus,r=_solid(s,g,dt,before,w,moves)
    n.need(type(bed) is dict and type(sus) is dict and set(bed)==set(sus)==cells,'GEO HYD solid support')
    n.need(type(r) is dict and set(r)=={'eroded_ng','deposited_ng','sediment_out_ng','sediment_transfers'},'solid receipt fields')
    er,dep=r['eroded_ng'],r['deposited_ng'];n.need(type(er) is dict and type(dep) is dict and set(er)==set(dep)==cells,'solid receipt support')
    delta=dict.fromkeys(cells,0);export=0
    allowed={(m['source'],m['destination']) for m in moves if m['source'] not in sea};seen=set()
    for row in r['sediment_transfers']:
        a,b,q=row['source'],row['destination'],n.bounded(row['amount_ng']);edge=(a,b)
        n.need(edge in allowed and edge not in seen and q>0,'sediment receipt face');seen.add(edge);delta[a]-=q
        if b in sea:export+=q
        else:delta[b]+=q
    n.need(n.bounded(r['sediment_out_ng'])==export,'sediment export receipt')
    for k in cells:
        e,d=n.bounded(er[k]),n.bounded(dep[k]);n.need(e<=s['bed_solid_ng'][k],'GEO erosion stock')
        n.need(n.bounded(bed[k])==s['bed_solid_ng'][k]-e+d,'GEO bed receipt')
        n.need(n.bounded(sus[k])==s['suspended_ng'][k]+e+delta[k]-d,'HYD suspension receipt')
    n.need(sum(bed.values())+sum(sus.values())+export==sum(s['bed_solid_ng'].values())+sum(s['suspended_ng'].values()),'solid stage ledger')
    hydro=dict(water_ng=w,suspended_ng=sus,rain_in_ng=n.bounded(s['rain_in_ng']+rain*len(land)),sea_in_ng=n.bounded(s['sea_in_ng']+ins),sea_out_ng=n.bounded(s['sea_out_ng']+outs),sediment_out_ng=n.bounded(s['sediment_out_ng']+export))
    geo=dict(bed_solid_ng=bed,elevation_mm=elevations(dict(s,bed_solid_ng=bed),g))
    s.update(hydro);s.update(geo);s['solver_tick']=tick
    return rain*len(land),rem*len(land),rounded,moves,r
