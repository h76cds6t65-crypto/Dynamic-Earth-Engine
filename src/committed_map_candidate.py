"""M167: pinned read-only committed topology and interval evidence, no terrain."""
import json, sqlite3
from pathlib import Path
from dataclasses import dataclass
from html import escape
from src.m0 import canonical, digest
from src.natural import need
from src.physical_durable_candidate import World, TABLES, clock
from src.aquifer_river_interface import Contact
from src.local_domain_candidate import packet, WATER
from src.nutrient_biomass_candidate import PACK
from src.estuary_interface_candidate import FIELDS, stock_row

@dataclass(frozen=True)
class Captured:
    payload: str
    pin: str

# Layout slots are not physical positions. Explicit topology only.
NODES=tuple('land/'+k for k in WATER)+('river/inlet','river/mouth','ocean/upper','ocean/lower','plant/bound')

def capture(path,contact,genesis,expected_head):
    need(type(contact) is Contact and type(genesis) is dict and set(genesis)=={'contact','state'},'genesis schema')
    need(canonical(genesis['contact'])==canonical(contact.identity),'genesis contact')
    packet(contact.runoff.land,genesis['state']['land'])
    w=World.__new__(World);w.contact=contact;w.genesis=canonical(genesis)
    w.identity=digest(['physical-durable-v1',contact.identity,w.genesis])
    w.db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None)
    try:
        w.db.execute('PRAGMA query_only=ON');w.db.execute('BEGIN')
        need({r[0] for r in w.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}==TABLES,'schema')
        final=w._verify();need(digest(final)==expected_head,'stale head')
        snapshots=[snapshot(genesis,0,False)];timeline=[]
        for seq,raw in w.db.execute('SELECT seq,receipt FROM journal ORDER BY seq'):
            r=json.loads(raw);s=r['native']['state'];snapshots.append(snapshot(s,seq,r['terminal']))
            for k,(a,b,v,z) in enumerate(r['native']['stages']):
                timeline.append(dict(seq=seq,stage=k+1,start_tick=a,end_tick=b,start_version=v,end_version=z,receipt_pin=digest(r),kind='INTERVAL_EVIDENCE_NOT_SNAPSHOT'))
        need(snapshots[-1]['pin']==expected_head,'head projection')
        b=contact.runoff;edges=[['river/inlet','river/mouth','declared_route'],['land/surface','river/inlet','prescribed_runoff']]
        edges += [['land/'+k,'river/inlet','bidirectional_contact'] for k,on in zip(('A','B'),contact.enabled) if on]
        if b.boundary=='SEA_OUTLET':edges.append(['river/mouth','ocean/upper','declared_outlet'])
        p=canonical(dict(identity=w.identity,head=expected_head,domain=b.land.domain.identity,area_mm2=b.land.domain.area_mm2,geometry=None,boundary=b.boundary,contacts=contact.identity['contacts'],edges=edges,snapshots=snapshots,timeline=timeline,scope='TRUSTED_LOCAL_COMMITTED_TOPOLOGY_NOT_TERRAIN'))
        return Captured(p,digest(json.loads(p)))
    finally:w.db.close()

def snapshot(s,seq,terminal):
    v,t=clock(s);x=s['state'];l=x['land'];b=l['biomass'];n=sum(b['cohorts'].values())
    need(set(x['river'])=={'inlet','mouth'} and set(x['ocean'])=={'upper','lower'},'stock schema')
    river=stock_row(x['river_known'],FIELDS[1:]);ocean={k:stock_row(x['ocean'][k],FIELDS) for k in ('upper','lower')}
    free={'land/'+k:l['water'][k] for k in WATER}|{'river/'+k:x['river'][k] for k in ('inlet','mouth')}|{'ocean/'+k:ocean[k]['water_ng'] for k in ('upper','lower')}
    rows=[dict(id=k,water_ng=free[k],kind='free') for k in NODES[:-1]]+[dict(id='plant/bound',water_ng=n*PACK['water'],kind='bound')]
    return dict(seq=seq,version=v,tick=t,pin=digest(s),terminal=terminal,rows=rows,free_water_ng=sum(free.values()),bound_water_ng=n*PACK['water'],land_nutrients_pmol=b['nutrient'],plant_elements_pmol={k:n*PACK[k] for k in ('C','N','P')},carbon_pmol=b['carbon_pmol'],other_ng=b['other_ng'],plant_other_ng=n*PACK['other'],cohorts=b['cohorts'],river_known=river,ocean=ocean)

def prepare(c,expected_identity,expected_head):
    need(type(c) is Captured,'capture type');p=json.loads(c.payload)
    need(digest(p)==c.pin and p['identity']==expected_identity and p['head']==expected_head,'capture pin/identity/head')
    return p

def views(c,expected_identity,expected_head,requests,*,indexed=True):
    p=prepare(c,expected_identity,expected_head);need(type(requests) is tuple,'requests')
    idx={s['seq']:s for s in p['snapshots']} if indexed else None
    out=[]
    for seq,lo,hi in requests:
        need(type(seq) is int and type(lo) is int and type(hi) is int and 0<=lo<hi<=len(NODES),'viewport')
        s=idx.get(seq) if indexed else next((x for x in p['snapshots'] if x['seq']==seq),None)
        if s is None:out.append(None);continue
        visible=set(NODES[lo:hi]);out.append(dict(identity=p['identity'],capture_pin=c.pin,seq=seq,version=s['version'],tick=s['tick'],state_pin=s['pin'],terminal=s['terminal'],geometry=None,area_mm2=p['area_mm2'],boundary=p['boundary'],slots=[lo,hi],rows=[r for r in s['rows'] if r['id'] in visible],edges=[e for e in p['edges'] if e[0] in visible and e[1] in visible],scope='WHOLE_STOCK_DISPLAY_ONLY'))
    return out

def svg(view):
    need(view is not None,'missing snapshot');rows=view['rows'];edges=view['edges'];lo,hi=view['slots']
    pos={k:(20+(i%3)*230,55+(i//3)*65) for i,k in enumerate(NODES)}
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="710" height="355" viewBox="0 0 710 355">','<rect width="710" height="355" fill="white"/>',f'<text x="20" y="22" font-size="15">Committed seq {view["seq"]}; v{view["version"]}; t={view["tick"]} ns</text>','<text x="20" y="39" font-size="11">Schematic slots only; no physical coordinates or terrain</text>']
    for a,b,k in edges:
        x,y=pos[a];u,v=pos[b];out.append(f'<line x1="{x+100}" y1="{y+22}" x2="{u+100}" y2="{v+22}" stroke="#8494a5" stroke-width="2"/>')
    for r in rows:
        x,y=pos[r['id']];out.append(f'<rect x="{x}" y="{y}" width="200" height="45" rx="4" fill="'+('#d5e8d5' if r['kind']=='bound' else '#d4e6f3')+'" stroke="#657888"/>');out.append(f'<text x="{x+6}" y="{y+16}" font-size="12">{escape(r["id"])}</text><text x="{x+6}" y="{y+34}" font-size="12">{r["water_ng"]} ng ({r["kind"]})</text>')
    out.append(f'<text x="20" y="337" font-size="11">{escape(view["boundary"])}; missing geometry; whole stocks, slots {lo}:{hi}</text></svg>')
    return '\n'.join(out)+'\n'
