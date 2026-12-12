"""M180: externally pinned synthetic elemental cap declaration, no write authority."""
from src.m0 import digest
from src.natural import need,bounded
from src.local_domain_candidate import Contract
from src.soil_nutrient_interface import step as native,BASIS
from src.solute_candidate import LAND

SCOPE='PINNED_SYNTHETIC_ELEMENTAL_CAPS_LOCAL_PROPOSAL_ONLY'
ELEMENTS=('N','P')
# IDs are canonical local owner paths, not independently writable aliases.
PATHS=tuple((el,k,phase) for el in ELEMENTS for k in LAND for phase in ('dissolved','solid'))+tuple((el,k,'elemental') for el in ELEMENTS for k in ('sorbed','amendment','plant-derived'))

def declaration(c,caps,source_id,version,start,end):
    return dict(domain=c.domain.identity,source_id=source_id,kind='DECLARED_SYNTHETIC_NOT_FIELD',unit='pmol_element_per_ng_water',version=version,start=start,end=end,caps=caps,paths=[list(p) for p in PATHS])

def propose(c,s,f,record,expected_pin,*,ordered=False):
    need(type(c) is Contract and type(s) is dict and type(f) is dict,'contract/state/forcing')
    need(type(record) is dict and set(record)=={'domain','source_id','kind','unit','version','start','end','caps','paths'},'source schema')
    need(type(expected_pin) is str and len(expected_pin)==64 and expected_pin==digest(record),'untrusted source pin')
    need(record['domain']==c.domain.identity and s.get('domain')==c.domain.identity,'foreign source')
    need(type(record['source_id']) is str and 0<len(record['source_id'])<=80 and record['kind']=='DECLARED_SYNTHETIC_NOT_FIELD' and record['unit']=='pmol_element_per_ng_water','unknown source/basis')
    v,t,e=map(bounded,(record['version'],record['start'],record['end']))
    need(v==s.get('version') and t<=s.get('tick',-1)<e and type(f.get('end')) is int and s['tick']<f['end']<=e,'stale source or outside support')
    rows=record['paths'];need(type(rows) is list and all(type(p) is list and len(p)==3 and all(type(x) is str for x in p) for p in rows),'pool identity schema')
    # Order is canonical in both paths; reference additionally checks uniqueness.
    paths=tuple(map(tuple,rows))
    if ordered: need(paths==PATHS,'pool identity mismatch')
    else: need(len(set(paths))==len(paths) and set(paths)==set(PATHS) and paths==PATHS,'pool identity mismatch')
    caps=record['caps'];need(type(caps) is dict and set(caps)==set(ELEMENTS),'element caps')
    for el in ELEMENTS:
        need(type(caps[el]) is dict and set(caps[el])==set(LAND),'cap owners')
        for k in LAND:bounded(caps[el][k])
        need(caps[el]['lake']==caps[el]['groundwater']==0,'inactive owner cap')
    need(f.get('basis')==BASIS and f.get('caps')==caps and all(type(f['caps'][el][k]) is int for el in ELEMENTS for k in LAND),'forcing cap mismatch')
    a=native(c,s,f)
    return dict(scope=SCOPE,authority=False,source_pin=expected_pin,source_id=record['source_id'],source_version=v,source_interval=[t,e],pool_paths=[p.copy() for p in rows],result=a)
