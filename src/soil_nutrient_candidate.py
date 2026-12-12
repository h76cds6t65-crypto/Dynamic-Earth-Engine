"""Offline N/P finite elemental stores; prescribed transfers, not sorption kinetics."""
from src.natural import need, bounded
from src.water_cycle_candidate import step as water_step
from src.solute_candidate import LAND, ADVECTION, partition
from src.catchment_exchange import exchange

SPECIES=('N','P')
LOCAL=('sorbed','plant','amendment')
REQUESTS=('adsorb','uptake','desorb','amend')


def component(water, w, start, end, pools, caps, requests):
    need(type(pools) is dict and set(pools)==set(LAND+LOCAL),'pool schema')
    need(type(caps) is dict and set(caps)==set(LAND),'capacity schema')
    need(type(requests) is dict and set(requests)==set(REQUESTS),'request schema')
    for v in (*caps.values(),*requests.values()): bounded(v)
    totals={}
    for k in LAND:
        row=pools[k]
        need(type(row) in (tuple,list) and len(row)==2,'partition row')
        d,s=map(bounded,row)
        totals[k]=bounded(d+s)
        need((d,s)==partition(totals[k],w[k],caps[k]),'start partition')
    for k in LOCAL: totals[k]=bounded(pools[k])
    edges=[]
    for link,a,b in ADVECTION:
        m=water['accepted_ng'][link]
        q=pools[a][0]*m//w[a] if w[a] else 0
        edges.append((link,a,b,q))
    remaining=pools['soil'][0]-sum(q for _,a,b,q in edges if a=='soil')
    need(remaining>=0,'dissolved donor')
    ads=min(requests['adsorb'],remaining); uptake=min(requests['uptake'],remaining-ads)
    edges.extend([('adsorb','soil','sorbed',ads),('uptake','soil','plant',uptake),
                  ('desorb','sorbed','soil',min(requests['desorb'],totals['sorbed'])),
                  ('amend','amendment','soil',min(requests['amend'],totals['amendment']))])
    r=exchange(totals,edges,start,end)
    after={k:list(partition(r['after_ng'][k],water['exchange']['after_ng'][k],caps[k])) for k in LAND}
    after.update({k:r['after_ng'][k] for k in LOCAL})
    return dict(after=after,transfers=r['transfers'],residual_pmol=r['residual_ng'])


def step(w,rates,soil_capacity,energy,start,end,pools,caps,requests,*,shared=True):
    for row in (pools,caps,requests): need(type(row) is dict and set(row)==set(SPECIES),'element schema')
    water=water_step(w,rates,soil_capacity,energy,start,end)
    result={}
    for i,k in enumerate(SPECIES):
        r=water if shared or i==0 else water_step(w,rates,soil_capacity,energy,start,end)
        result[k]=component(r,w,start,end,pools[k],caps[k],requests[k])
    return dict(water=water,elements=result,scope='PRESCRIBED_NP_NOT_ACTIVATED')
