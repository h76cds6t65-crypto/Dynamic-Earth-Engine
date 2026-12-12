"""M174: declared mouth-only passive constituent transport over actual M162/M155.
Counterfactual water-only prefix, not an authority or a subsequent cycle.
"""
from copy import deepcopy
from src.m0 import digest
from src.natural import need, bounded
from src.staged_runoff_candidate import Binding, step as freshwater
from src.estuary_interface_candidate import PreparedOutlet, BASIS, FIELDS, stock_row
from src.moisture_condensation_candidate import T0

SCOPE='DECLARED_MOUTH_ONLY_IDEAL_HEAT_SPECIES_NOT_ACTIVATED'


def declaration(b,s):
    need(type(b) is Binding and b.boundary=='SEA_OUTLET','explicit sea outlet')
    need(type(s) is dict and set(s)=={'binding','land','river','river_known','ocean'},'canonical stock schema')
    need(s['binding']==b.identity,'domain binding')
    l=s['land'];need(l['domain']==b.land.domain.identity and b.land.domain.world.startswith('m174-'),'new synthetic domain')
    need(type(l['version']) is int and l['version']==0 and type(l['tick']) is int and l['tick']==0,'genesis only')
    need(type(s['river']) is dict and set(s['river'])=={'inlet','mouth'},'river stock IDs')
    for q in s['river'].values():bounded(q)
    k=stock_row(s['river_known'],FIELDS[1:]);need(k['salt_ng']==0,'fresh mouth')
    need(s['river']['mouth']>0 or not any(k.values()),'dry genesis mouth')
    need(type(s['ocean']) is dict and set(s['ocean'])=={'upper','lower'},'ocean IDs')
    for row in s['ocean'].values():
        o=stock_row(row,FIELDS);need(bounded(o['water_ng']+o['salt_ng'])>0,'wet ocean')
    d=b.land.domain
    return dict(binding=deepcopy(b.identity),genesis_pin=digest(s),clock=d.epoch+':ns',basis=dict(BASIS),
                owner=b.identity['river']+':mouth',inlet_basis='DECLARED_ZERO_COMPONENTS',
                runoff_basis='DECLARED_ZERO_COMPONENTS',scope=SCOPE)


def step(b,s,f,decl,expected_pin,*,prepared=False):
    need(type(decl) is dict and digest(decl)==digest(declaration(b,s)) and digest(decl)==expected_pin,'declaration or pin mismatch')
    need(type(f) is dict and set(f)=={'pin','binding','land','runoff_end','route_end','end','runoff_ng','export_ng'},'forcing schema')
    need(f['pin']==digest(s) and f['binding']==b.identity,'forcing pin/binding')
    l=s['land'];lf=f['land'];need(type(lf) is dict and l['land']['heat']==0 and l['water']['vapor']==0 and l['air'][1]==T0 and lf.get('donor_k')==T0 and type(lf.get('evap_rate')) is int and lf['evap_rate']==0 and type(lf.get('energy_nj')) is int and lf['energy_nj']==0,'zero excess land/air energy basis only')
    # M162 rejects all nonzero river_known. Its run is explicitly a counterfactual
    # freshwater reference, NOT a second transaction or a write to actual stocks.
    projected=deepcopy(s);projected['river_known']=dict.fromkeys(FIELDS[1:],0)
    pf=deepcopy(f);pf['pin']=digest(projected)
    ref=freshwater(b,projected,pf,prepared=prepared)
    need(ref['state']['land']['land']['heat']==0 and ref['state']['land']['water']['vapor']==0 and ref['state']['land']['air'][1]==T0,'unexpected land energy change')
    r=ref['route_receipt'];prior={k:ref['runoff_receipt']['after_ng'][k] for k in ('inlet','mouth')}
    # Reuse actual M155 on the real declared mouth stock and the actual prior route.
    ctx=ref['terminal_receipt']['context']
    p=PreparedOutlet(b.rows,prior,r,'mouth',b.boundary,ctx)
    es=dict(context=ctx,route_pin=p.route_pin,tick=f['route_end'],basis=dict(decl['basis']),river_known=deepcopy(s['river_known']),ocean=deepcopy(s['ocean']))
    terminal=p.export(es,digest(es),f['export_ng'],f['route_end'],f['end'])
    out=deepcopy(ref['state']);out['river_known']=deepcopy(terminal['river_known']);out['ocean']=deepcopy(terminal['ocean'])
    need(out['river']==terminal['network_water_ng'],'water-only reference mismatch')
    def totals(z):
        v={k:z['river_known'][k]+sum(row[k] for row in z['ocean'].values()) for k in FIELDS[1:]}
        v['water_ng']=sum(z['land']['water'].values())+sum(z['river'].values())+sum(row['water_ng'] for row in z['ocean'].values());return v
    before,after=totals(s),totals(out);res={k:after[k]-before[k] for k in FIELDS}
    need(not any(res.values()),'stock closure')
    return dict(state=out,start_pin=digest(s),end_pin=digest(out),declaration_pin=expected_pin,water_reference_pin=ref['start_pin'],water_reference=ref,terminal_receipt=terminal,stages=ref['stages'],before=before,after=after,residual=res,scope=SCOPE)
