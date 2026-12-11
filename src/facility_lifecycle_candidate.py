"""Read-only supplied facility observations; no inferred damage or retirement."""
from copy import deepcopy
from src.m0 import digest
from src.exposure_time_candidate import summarize
from src.subsurface_view_candidate import binding

STATES=frozenset(('UNKNOWN','OPERATIONAL','IMPAIRED','SUSPENDED','ABANDONED','RETIRED'))
PRESENCE=frozenset(('UNKNOWN','PRESENT','REMAINS'))
KINDS=frozenset(('building','bridge','farm_equipment','road','other'))

def need(ok,msg):
    if not ok: raise ValueError(msg)
def label(v):return type(v) is str and 0<len(v)<=128
def nonneg(v):return type(v) is int and v>=0

def project(data,pin,*,indexed=True):
    need(type(data) is dict and set(data)=={'world','cells','assets','observations','asof','exposure'} and digest(data)==pin,'input schema/pin')
    need(label(data['world']) and type(indexed) is bool,'world/mode')
    cells=data['cells'];need(type(cells) is list and bool(cells) and all(label(c) for c in cells) and len(set(cells))==len(cells),'cells')
    cellset=set(cells); assets=data['assets'];need(type(assets) is dict and all(label(k) for k in assets),'assets')
    for a in assets.values():
        need(type(a) is dict and set(a)=={'kind','owner','cell','material_inventory_ng'},'asset fields')
        need(type(a['kind']) is str and a['kind'] in KINDS and label(a['owner']) and label(a['cell']) and a['cell'] in cellset,'asset binding')
        m=a['material_inventory_ng'];need(m is None or (type(m) is dict and all(label(k) and nonneg(v) for k,v in m.items())),'inventory')
    q=data['asof'];need(type(q) is list and len(q)==2 and all(nonneg(v) for v in q),'asof')
    obs=data['observations'];need(type(obs) is list,'observations')
    ids=set();positions=set();ordered=[]
    for e in obs:
        need(type(e) is dict and set(e)=={'id','asset','world','tick','seq','functional','presence','obstruction','source'},'observation schema')
        need(label(e['id']) and e['id'] not in ids and label(e['asset']) and e['asset'] in assets and e['world']==data['world'] and label(e['source']),'observation binding/id')
        need(nonneg(e['tick']) and nonneg(e['seq']),'event time'); pos=(e['tick'],e['seq']);need(pos not in positions,'duplicate position')
        need(type(e['functional']) is str and e['functional'] in STATES and type(e['presence']) is str and e['presence'] in PRESENCE and (e['obstruction'] is None or type(e['obstruction']) is bool),'state fields')
        ids.add(e['id']);positions.add(pos);ordered.append((pos,e))
    ordered.sort(key=lambda p:p[0]);retired=set();groups={k:[] for k in assets} if indexed else None
    for pos,e in ordered:
        k=e['asset'];need(k not in retired or e['functional']=='RETIRED','retired service ID cannot reopen')
        if e['functional']=='RETIRED':retired.add(k)
        if indexed and pos<=tuple(q):groups[k].append(e)
    ex=data['exposure']; exposure=None
    if ex is not None:
        need(type(ex) is dict and set(ex)=={'area_mm2','density_kg_m3','threshold_mm','start_ns','end_ns','rows'} and ex['end_ns']==q[0],'exposure window')
        exposure=summarize(tuple(cells),ex['area_mm2'],ex['density_kg_m3'],ex['threshold_mm'],data['world'],ex['start_ns'],ex['end_ns'],ex['rows'],indexed=indexed)
    out={}
    for k,a in sorted(assets.items()):
        history=groups[k] if indexed else [e for pos,e in ordered if pos<=tuple(q) and e['asset']==k]
        state={f:history[-1][f] for f in ('functional','presence','obstruction')} if history else dict(functional='UNKNOWN',presence='UNKNOWN',obstruction=None)
        out[k]=dict(registry=deepcopy(a),state=state,history=deepcopy(history),exposure=deepcopy(exposure['cells'][a['cell']]) if exposure else None)
    need(digest(data)==pin,'input mutated')
    return dict(world=data['world'],input_sha256=pin,asof=q.copy(),assets=out,exposure=exposure,scope='supplied synthetic observations only; no authority, damage inference or material transfer')

def historical_registry(frame,pin):
    need(digest(frame)==pin,'frame pin');b=binding(frame);c=frame['civil']
    need(b['identity'].get('schema')==19,'historical schema')
    unknown=dict(functional='UNKNOWN',presence='UNKNOWN',obstruction=None)
    return dict(binding=b,frame_sha256=pin,registered_cells={k:dict(registry=deepcopy(v['registry']),state=unknown.copy()) for k,v in sorted(frame['cells'].items()) if v['registry'].get('registered_use') in ('farm','house','road')},projects={k:dict(registry=deepcopy(v),state=unknown.copy()) for k,v in sorted(c['projects'].items())},scope='historical registry only; projects are not inferred physical assets; no lifecycle observations')
