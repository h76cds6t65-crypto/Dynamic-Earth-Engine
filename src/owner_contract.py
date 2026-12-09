"""Candidate trusted-host adapter for schema19 abstract stock exchange only."""
from dataclasses import dataclass
from types import MappingProxyType
from src import m0_v19 as runtime, m0_v18 as base, coupling as c
from src.m0 import MAX, Rejected, canonical, digest
import json

SUPPORT='two-village-abstract-ledger-v1'
MODULES=MappingProxyType({'HYD':'HYD:ledger-v1','CIV':'CIV:ledger-v1'})
@dataclass(frozen=True)
class Field:
    path: str
    owner: str
    unit: str
    frame: str
    version: int

def expected_fields():
    return tuple(Field(f'{group}/{kind}/{name}',r['owner'],r['unit'],base.FRAME,1)
                 for kind,r in sorted(base.REGISTRY.items())
                 for group,names in (('stock',sorted(base.ACCOUNTS)),('boundary',('in','out')))
                 for name in names)

def require(ok,reason):
    if not ok: raise Rejected(reason)

@dataclass(frozen=True)
class Registry:
    rows: tuple
    def __post_init__(self):
        require(type(self.rows) is tuple and all(type(r) is Field and all(type(x) is str for x in (r.path,r.owner,r.unit,r.frame)) and type(r.version) is int for r in self.rows),'registry type')
        require(len(self.rows)==len({r.path for r in self.rows}),'duplicate field writer')
        require(set(self.rows)==set(expected_fields()),'registry missing or incompatible field')
        object.__setattr__(self,'_index',MappingProxyType({r.path:r for r in self.rows}))
    def get(self,path,*,reference=False):
        result=next((r for r in self.rows if r.path==path),None) if reference else self._index.get(path)
        require(result is not None,'unknown registered field');return result

REGISTRY=Registry(expected_fields())

def packet(module,proposal,*,start=0,end=250_000_000,version=0):
    return dict(runtime.identity('civil'),module=module,field_version=1,source_version=version,target_version=version+1,
                interval=[start,end],support=SUPPORT,proposal=proposal,payload_hash=digest(proposal))

def compile_step(key,version,start,end,submissions,*,registry=REGISTRY):
    """Pure compile; authenticated producer identity is assumed supplied by trusted host.
    No live-state read here: exact retries may compile after a commit. Core checks version/lease.
    """
    base.integer(version,0,MAX-1);base.tick(start);base.tick(end)
    require(end>start and end-start<=c.MAX_INTERVAL,'interval')
    require(type(registry) is Registry,'registry')
    require(type(submissions) is list and 1<=len(submissions)<=c.MAX_PROPOSALS,'submission budget')
    rows=[];seen=set();ident=runtime.identity('civil')
    for entry in submissions:
        require(type(entry) in (list,tuple) and len(entry)==2,'submission shape')
        caller,p=entry
        require(type(caller) is str and caller in MODULES.values(),'unregistered producer')
        base.exact(p,(*ident,'module','field_version','source_version','target_version','interval','support','proposal','payload_hash'))
        require(all(type(p[k]) is type(v) and p[k]==v for k,v in ident.items()),'world/schema')
        require(p['module']==caller,'producer mismatch')
        require(type(p['field_version']) is int and p['field_version']==1,'field version')
        require(type(p['source_version']) is int and type(p['target_version']) is int and p['source_version']==version and p['target_version']==version+1,'source/target version')
        require(type(p['interval']) is list and len(p['interval'])==2 and all(type(t) is int for t in p['interval']) and p['interval']==[start,end],'interval mismatch')
        require(p['support']==SUPPORT,'spatial support')
        q=p['proposal'];base.exact(q,('id','owner','after','reads','writes','flow'));base.label(q['id'])
        require(q['id'] not in seen,'duplicate proposal');seen.add(q['id'])
        require(type(q['owner']) is str and MODULES.get(q['owner'])==caller,'owner/producer mismatch')
        f=q['flow'];base.exact(f,('kind','unit','frame','source','destination','rate','mode','boundary'))
        base.label(f['kind']);require(f['kind'] in base.REGISTRY,'unknown quantity')
        require(type(q['writes']) is list and 1<=len(q['writes'])<=2,'write set')
        require(type(q['reads']) is list and len(q['reads'])<=4,'read set')
        for row in q['writes']:
            base.exact(row,('kind','account'));base.label(row['kind']);base.label(row['account'])
            field=registry.get(f"stock/{row['kind']}/{row['account']}")
            require(field.owner==q['owner'] and field.unit==f['unit'] and field.frame==f['frame'] and row['kind']==f['kind'],'field ownership/unit/frame')
        for row in q['reads']:
            base.exact(row,('kind','account','value'));base.label(row['kind']);base.label(row['account']);registry.get(f"stock/{row['kind']}/{row['account']}")
        if f['mode'] in ('input','output'):
            field=registry.get(f"boundary/{f['kind']}/"+('in' if f['mode']=='input' else 'out'))
            require(field.owner==q['owner'] and field.unit==f['unit'] and field.frame==f['frame'],'boundary ownership')
        try: hashed=digest(q)
        except (TypeError,ValueError,OverflowError,RecursionError) as exc: raise Rejected('proposal encoding') from exc
        require(hashed==p['payload_hash'],'payload hash')
        # copy to avoid aliasing caller data; stable ordering of proposals only.
        rows.append(json.loads(canonical(q)))
    return runtime.command(key,version,'step',to=end,proposals=sorted(rows,key=lambda q:q['id']))

def execute(world,key,version,start,end,submissions,generation,*,registry=REGISTRY):
    require(world.profile=='civil','civil ledger required')
    cmd=compile_step(key,version,start,end,submissions,registry=registry)
    # Match interval start inside same versioned snapshot. On retry the core's exact payload
    # is used; no late changes allowed for new version. A concurrent commit is rejected by core.
    s=world.snapshot()
    if s['version']==version:require(s['tick']==start,'snapshot interval start')
    else:
        # Old packet may be an exact retry; recover original interval from journal predecessor.
        old=world.db.execute('SELECT payload FROM journal19 WHERE actor=? AND key=?',('coordinator',key)).fetchone()
        require(old is not None and old[0]==canonical(cmd),'stale version or retry mismatch')
        prior_tick=0 if version==0 else None
        if version>0:
            row=world.db.execute('SELECT receipt FROM journal19 WHERE version=?',(version,)).fetchone()
            if row:prior_tick=json.loads(row[0])['tick']
        require(prior_tick==start,'retry interval start')
    return world.execute('coordinator',cmd,generation)
