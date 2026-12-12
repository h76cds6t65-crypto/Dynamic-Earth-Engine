"""Offline prescribed trace inventories on M130 carrier receipts; no equilibrium."""
from fractions import Fraction
from src.natural import need, bounded
from src.ocean_layers_candidate import step as carrier_step, LAYERS
from src.catchment_exchange import exchange

FIELDS=('dic_pmol_c','alkalinity_peq','o2_pmol','nitrate_pmol','phosphate_pmol')
# Nominal declared conversion constants, mg/mol. DIC is carbon mass only;
# alkalinity is an equivalent quantity, not molecular mass.
MOLAR_MG={'dic_pmol_c':12000,'o2_pmol':32000,'nitrate_pmol':62000,'phosphate_pmol':95000}


def mass_ng(field, amount):
    bounded(amount)
    need(field in MOLAR_MG,'mass conversion not defined')
    return Fraction(amount*MOLAR_MG[field],10**6)


def step(carrier, air_nj, swap_ng, fresh_ng, heat_nj, dissolved, start, end, *, fused=True):
    r=carrier_step(carrier,air_nj,swap_ng,fresh_ng,heat_nj,start,end)
    need(type(dissolved) is dict and set(dissolved)==set(LAYERS),'dissolved stores')
    total={a:carrier[a]['water_ng']+carrier[a]['salt_ng'] for a in LAYERS}
    for a,row in dissolved.items():
        need(type(row) is dict and set(row)==set(FIELDS),'dissolved fields')
        for v in row.values(): bounded(v)
        need(total[a]>0 or not any(row.values()),'dry dissolved stock')
    parcels=[]
    for p in r['parcels']:
        a=p['source']; m=p['solution_ng']; den=total[a]
        amounts={k:dissolved[a][k]*m//den if den else 0 for k in FIELDS}
        parcels.append(dict(id=p['id'],source=a,target=p['target'],carrier_ng=m,amounts=amounts))
    if fused:
        incoming={a:dict.fromkeys(FIELDS,0) for a in LAYERS}
        outgoing={a:dict.fromkeys(FIELDS,0) for a in LAYERS}
        for p in parcels:
            for k,q in p['amounts'].items():
                outgoing[p['source']][k]+=q; incoming[p['target']][k]+=q
        after={a:{} for a in LAYERS}
        for a in LAYERS:
            for k in FIELDS:
                need(outgoing[a][k]<=dissolved[a][k],'finite dissolved donor')
                after[a][k]=bounded(dissolved[a][k]-outgoing[a][k]+incoming[a][k])
    else:
        after={a:{} for a in LAYERS}
        for k in FIELDS:
            edges=[(p['id'],p['source'],p['target'],p['amounts'][k]) for p in parcels]
            e=exchange({a:dissolved[a][k] for a in LAYERS},edges,start,end)
            for a in LAYERS: after[a][k]=e['after_ng'][a]
    for a,row in after.items():
        need(r['stocks'][a]['water_ng']+r['stocks'][a]['salt_ng']>0 or not any(row.values()),'dry end dissolved stock')
    residual={k:sum(after[a][k]-dissolved[a][k] for a in LAYERS) for k in FIELDS}
    need(not any(residual.values()),'dissolved conservation')
    return dict(carrier=r,parcels=parcels,after=after,residual=residual,scope='PASSIVE_TRACE_NOT_ACTIVATED')
