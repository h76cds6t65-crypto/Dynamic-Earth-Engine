"""Bounded CLM/MAP/HYD owner staging; trusted local host, not a public API."""
from src import natural as n
from src.spatial import ocean_mask, LOW, HIGH

HYD_FIELDS = frozenset(('water_ng','suspended_ng','sea_in_ng','sea_out_ng','sediment_out_ng'))


def _field(reg, key, owner, unit):
    n.need(reg.get(key)==dict(owner=owner,unit=unit,mutable=True,frame='local-static'), 'coast field contract')


def _map_stage(s, level, g):
    return ocean_mask(s['elevation_mm'],level,g)


def _hyd_stage(s, level, sea, g):
    w=s['water_ng'].copy(); sus=s['suspended_ng'].copy(); ins=outs=solid=0
    for k in sea:
        target=n.bounded((level-s['elevation_mm'][k])*g[-2]); d=target-w[k]
        ins+=max(0,d); outs+=max(0,-d); w[k]=target; solid+=sus[k]; sus[k]=0
    patch=dict(water_ng=w,suspended_ng=sus,sea_in_ng=n.bounded(s['sea_in_ng']+ins),
               sea_out_ng=n.bounded(s['sea_out_ng']+outs),sediment_out_ng=n.bounded(s['sediment_out_ng']+solid))
    return patch,dict(sea_in_ng=ins,sea_out_ng=outs,sediment_out_ng=solid)


def reconcile(s,level,g):
    """Only on coordinator-private staged state; caller verifies entire natural state.
    No input mutation until all three staged writes and ledgers pass.
    """
    n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    reg=s['config']['registry']; cells=set(g[0]); _field(reg,'sea_level_mm','CLM','mm')
    for k in sorted(cells):
        _field(reg,'sea_mask/'+k,'MAP','bool')
        _field(reg,'water_ng/'+k,'HYD','ng'); _field(reg,'suspended_ng/'+k,'HYD','ng')
    for k in sorted(HYD_FIELDS-{'water_ng','suspended_ng'}): _field(reg,k,'HYD','ng')
    sea=_map_stage(s,level,g)
    n.need(type(sea) is list and sea==ocean_mask(s['elevation_mm'],level,g),'MAP mask mismatch')
    patch,flux=_hyd_stage(s,level,sea,g)
    n.need(type(patch) is dict and set(patch)==HYD_FIELDS,'HYD write set')
    n.need(type(flux) is dict and set(flux)=={'sea_in_ng','sea_out_ng','sediment_out_ng'},'HYD flux fields')
    w,ss=patch['water_ng'],patch['suspended_ng']; mask=set(sea)
    n.need(type(w) is dict and type(ss) is dict and set(w)==set(ss)==cells,'HYD support')
    ins=outs=solid=0
    for k in cells:
        n.bounded(w[k]); n.bounded(ss[k]); old=s['water_ng'][k]
        if k in mask:
            n.need(w[k]==(level-s['elevation_mm'][k])*g[-2] and ss[k]==0,'HYD ocean state')
            d=w[k]-old; ins+=max(0,d); outs+=max(0,-d); solid+=s['suspended_ng'][k]
        else: n.need(w[k]==old and ss[k]==s['suspended_ng'][k],'HYD inland write')
    for k,q in (('sea_in_ng',ins),('sea_out_ng',outs),('sediment_out_ng',solid)):
        n.need(n.bounded(flux[k])==q and n.bounded(patch[k])==s[k]+q,'HYD boundary ledger')
    old=set(s['sea']); receipt=dict(inundated=sorted(mask-old),disconnected=sorted(old-mask),**flux)
    s.update(patch,sea=sea,sea_level_mm=level)
    return receipt
