"""Read-only committed diagnostic frames; bounded checkpoint/delta display storage."""
from copy import deepcopy
from src.m0 import digest
from src import micro_world_map as maps, civil_geography_candidate as civ


def need(ok,msg):
    if not ok: raise ValueError(msg)


def frame(s,identity,source_hash,baseline,observation=None,transition=None):
    v=maps.project(s,identity,source_hash,baseline=baseline,baseline_hash=digest(baseline))
    need(v['ledger']['water_residual_ng']==v['ledger']['solid_residual_ng']=='0','ledger')
    c=civ.project(s,identity,source_hash)
    need(c['source_hash']==source_hash and c['version']==v['version'] and c['tick_ns']==v['tick_ns'],'civil binding')
    if observation is not None:
        need(identity['profile']=='natural' and observation['state_sha256']==source_hash and observation['version']==s['version'] and observation['tick_ns']==s['tick'],'observation binding')
    if transition is not None:
        need(transition['after_version']==s['version'] and transition['end_ns']==s['tick'] and transition['before_version']+1==s['version'],'transition binding')
        need((transition['start_ns']==transition['end_ns'])==(transition['interval'] is None),'time support')
    rows={}
    for q in v.pop('cells'):
        k=q['id']; r=c['cells'][k]
        need(q['ocean']==r['ocean'] and q['use']==r['registered_use'],'same cell')
        rows[k]=dict(natural=q,registry=r)
    c.pop('cells')
    return dict(map=v,civil=c,cells=rows,observation=deepcopy(observation),transition=deepcopy(transition))


def identity(f):
    return (f['map']['identity'],f['map']['grid'],f['map']['comparison_hash'])


def valid_sequence(frames):
    need(bool(frames),'empty stream')
    a=frames[0]; keys=set(a['cells'])
    for i,f in enumerate(frames):
        need(identity(f)==identity(a) and set(f['cells'])==keys,'mixed stream')
        m=f['map']; c=f['civil']
        need(m['version']==a['map']['version']+i and m['source_hash']==c['source_hash'] and m['version']==c['version'] and m['tick_ns']==c['tick_ns'],'version binding')
        if i: need(int(m['tick_ns'])>=int(frames[i-1]['map']['tick_ns']),'time order')


def pack(frames,*,delta=False):
    valid_sequence(frames); out=[]; prev={}
    for i,f in enumerate(frames):
        full=not delta or i%4==0
        cells={k:v for k,v in f['cells'].items() if full or v!=prev[k]}
        out.append(dict(full=full,meta=deepcopy({k:v for k,v in f.items() if k!='cells'}),cells=deepcopy(cells),sha256=digest(f)))
        prev=f['cells']
    return out


def seek(records,index,expected):
    need(type(index) is int and 0<=index<len(records) and len(records)==len(expected),'index or coverage')
    start=index
    while start>=0 and not records[start]['full']: start-=1
    need(start>=0 and index-start<=3,'checkpoint distance')
    cells={}; result=None
    for i in range(start,index+1):
        r=records[i]; need(set(r)=={'full','meta','cells','sha256'} and type(r['full']) is bool,'record shape')
        if i==start: cells=deepcopy(r['cells'])
        else:
            need(not r['full'] and set(r['cells'])<=set(cells),'delta keys'); cells.update(deepcopy(r['cells']))
        result=dict(deepcopy(r['meta']),cells=deepcopy(cells))
        need(r['sha256']==expected[i]==digest(result),'trusted frame digest')
    return result
