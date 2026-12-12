"""Offline elemental projection; not species reactions or authoritative writes."""
from types import MappingProxyType
from src.natural import need, bounded
from src.chemistry_candidate import ELEMENTS, SPECIES
from src.catchment_exchange import exchange

# owner, element, native form, atoms per native unit
FIELDS=MappingProxyType({
    'air_c':('CLM','C','CO2',SPECIES['CO2'][1][ELEMENTS.index('C')]),
    'ocean_c':('HYD','C','DIC_C',1), 'soil_c':('GEO','C','organic_C',1),
    'plant_c':('ECO','C','biomass_C',1), 'rock_c':('GEO','C','carbonate_C',1),
    'air_n':('CLM','N','N2',SPECIES['N2'][1][ELEMENTS.index('N')]),
    'soil_n':('GEO','N','soil_N',1), 'water_n':('HYD','N','water_N',1),
    'soil_p':('GEO','P','soil_P',1), 'water_p':('HYD','P','water_P',1)})
UNITS=MappingProxyType({'pmol_atom':1,'mol_atom':10**12})
TRACKED=('C','N','P')


def step(state, packets, start, end, *, fused=True):
    need(type(state) is dict and set(state)=={'world','version','tick','stocks','seen'},'state schema')
    world=state['world'];version=bounded(state['version']);tick=bounded(state['tick'])
    need(type(world) is str and 0<len(world)<=128,'world')
    need(type(start) is int and type(end) is int and start==tick and 0<=start<end,'clock')
    bounded(end);bounded(version+1)
    stocks=state['stocks'];seen=state['seen']
    need(type(stocks) is dict and set(stocks)==set(FIELDS),'stock registry')
    need(type(seen) is list and all(type(k) is str and 0<len(k)<=128 for k in seen) and len(set(seen))==len(seen),'seen ids')
    known=set(seen); before={k:bounded(bounded(v)*FIELDS[k][3]) for k,v in stocks.items()}
    need(type(packets) in (list,tuple),'packets')
    edges=[]
    for p in packets:
        need(type(p) is dict and set(p)=={'id','world','version','start','end','source','target','source_owner','target_owner','element','unit','amount'},'packet schema')
        k=p['id'];need(type(k) is str and 0<len(k)<=128 and k not in known,'duplicate id');known.add(k)
        need(p['world']==world and type(p['version']) is int and p['version']==version and type(p['start']) is int and type(p['end']) is int and (p['start'],p['end'])==(start,end),'packet provenance')
        a,b=p['source'],p['target'];need(type(a) is str and type(b) is str and a in FIELDS and b in FIELDS and a!=b,'endpoint')
        x,y=FIELDS[a],FIELDS[b];need((p['source_owner'],p['target_owner'])==(x[0],y[0]) and x[1]==y[1]==p['element'],'owner/element')
        u=p['unit'];need(type(u) is str and u in UNITS,'unit')
        q=bounded(bounded(p['amount'])*UNITS[u]);need(q%x[3]==q%y[3]==0,'native divisibility')
        edges.append((k,a,b,q))
    if fused:
        inc=dict.fromkeys(FIELDS,0);out=dict.fromkeys(FIELDS,0)
        for _,a,b,q in edges:out[a]+=q;inc[b]+=q
        after={}
        for k,v in before.items():
            need(out[k]<=v,'finite donor');after[k]=bounded(v-out[k]+inc[k])
    else:
        after={}
        for el in TRACKED:
            r=exchange({k:v for k,v in before.items() if FIELDS[k][1]==el},[e for e in edges if FIELDS[e[1]][1]==el],start,end)
            after.update(r['after_ng'])
    residual={el:sum(after[k]-before[k] for k in FIELDS if FIELDS[k][1]==el) for el in TRACKED}
    need(not any(residual.values()),'element closure')
    native={k:after[k]//FIELDS[k][3] for k in FIELDS}
    return dict(state=dict(world=world,version=version+1,tick=end,stocks=native,seen=sorted(known)),
                before_pmol_atom=before,after_pmol_atom=after,transfers=[list(e) for e in sorted(edges)],
                residual_pmol_atom=residual,scope='ELEMENT_PROJECTION_NOT_ACTIVATED')
