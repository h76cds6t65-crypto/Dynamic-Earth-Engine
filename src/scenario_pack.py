"""Bounded local declarative scenarios. Trusted host; no plugins or eval."""
from dataclasses import dataclass
import json,re,tempfile
from pathlib import Path
from src import m0_v19 as rt, local_play as lp, player_intents as pi
from src.m0 import Rejected, canonical,digest

MAX_BYTES=32768
MAX_STEPS=32
CLOCK_STEP=250_000_000
ID=re.compile(r'[A-Za-z0-9_-]{1,48}\Z')
PEOPLE=('alice','bob')
STATES={'project':('ACTIVE','COMPLETE','CANCELLED'),'contract':('OFFERED','ACCEPTED','IN_TRANSIT','DELIVERED','WITHDRAWN','EXPIRED')}

def require(ok):
    if not ok: raise Rejected('invalid scenario or unavailable exercise')
def ident(x):return type(x) is str and ID.fullmatch(x) is not None
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def prose(x):return type(x) is str and 0<len(x)<=256 and all(ord(c)>=32 and not 127<=ord(c)<=159 and not 0xD800<=ord(c)<=0xDFFF and not 0x202A<=ord(c)<=0x202E and not 0x2066<=ord(c)<=0x2069 for c in x)
def pairs(items):
    result={}
    for k,v in items:
        require(k not in result);result[k]=v
    return result

def _check(p):
    exact(p,('schema','id','title','profile','steps'))
    require(type(p['schema']) is int and p['schema']==1 and ident(p['id']) and prose(p['title']) and p['profile'] in ('civil','natural'))
    require(type(p['steps']) is list and 1<=len(p['steps'])<=MAX_STEPS)
    keys=set();elapsed=0
    for s in p['steps']:
        require(type(s) is dict and prose(s.get('text')));kind=s.get('kind')
        if kind=='action':
            exact(s,('kind','text','person','key','op','args'));require(p['profile']=='civil' and s['person'] in PEOPLE and ident(s['key']) and s['key'] not in keys)
            keys.add(s['key']);op=s['op'];require(type(op) is str and op in pi.FIELDS);a=s['args'];exact(a,pi.FIELDS[op]);
            for k,v in a.items():require(integer(v,1,10**12) if k in ('grain_g','price','expiry') else ident(v))
        elif kind=='clock':
            exact(s,('kind','text','delta_ns'));require(integer(s['delta_ns'],1,CLOCK_STEP));elapsed+=s['delta_ns'];require(elapsed<=8_000_000_000)
        elif kind=='goal':
            exact(s,('kind','text','person','object','id','status'));require(p['profile']=='civil' and s['person'] in PEOPLE and type(s['object']) is str and s['object'] in STATES and ident(s['id']) and s['status'] in STATES[s['object']])
        elif kind=='observe':
            exact(s,('kind','text','person','scope'));require(s['person'] in (('observer',)+PEOPLE if p['profile']=='civil' else ('observer',)) and s['scope'] in ('personal','village','overview'))
        else:require(False)

@dataclass(frozen=True,slots=True)
class Pack:
    _canonical:str
    def __post_init__(self):
        # Also validate direct construction, so pack is not a bypass.
        require(type(self._canonical) is str)
        try:
            require(len(self._canonical.encode('utf-8'))<=MAX_BYTES);p=json.loads(self._canonical,object_pairs_hook=pairs,parse_constant=lambda _:require(False));_check(p);require(canonical(p)==self._canonical)
        except (ValueError,TypeError,RecursionError,UnicodeError):require(False)
    @property
    def checksum(self):return digest(json.loads(self._canonical))
    def data(self):return json.loads(self._canonical)

def load(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES)
    try:
        p=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _:require(False));_check(p)
        return Pack(canonical(p))
    except (ValueError,TypeError,RecursionError,UnicodeError):require(False)

class Tutorial:
    """Fresh disposable world. Each exercise requires explicit host invocation.
    No caller-provided save path. Not a security boundary against host code.
    """
    def __init__(self,pack):
        require(type(pack) is Pack);self._data=pack.data();self.pack=pack;self.index=0;self._pending=None;self.closed=False;self._blocked=False
        self._tmp=tempfile.TemporaryDirectory(prefix='dee-tutorial-')
        try:self.world=rt.World(Path(self._tmp.name)/'tutorial.db',profile=self._data['profile']);self.host=lp.LocalHost(self.world)
        except BaseException:self._tmp.cleanup();raise
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
    def close(self):
        if not self.closed:
            self.closed=True;self.world.close();self._tmp.cleanup()
    def current(self):
        require(not self.closed);return json.loads(canonical(self._data['steps'][self.index])) if self.index<len(self._data['steps']) else None
    def _done(self,result):self.index+=1;self._pending=None;return result
    def preview(self):
        s=self.current();require(not self._blocked and s is not None and s['kind']=='action');self.host.select(s['person']);self.host.grant();r,t=self.host.preview(s['key'],s['op'],s['args']);self._pending=t;return r
    def confirm(self):
        s=self.current();require(not self._blocked and s is not None and s['kind']=='action' and self._pending is not None)
        r=self.host.confirm(self._pending);self._pending=None
        return self._done(r) if r['status']!='UNAVAILABLE' else r
    def next(self):
        s=self.current();require(not self._blocked and s is not None and s['kind']!='action');kind=s['kind']
        if kind=='clock':
            target=self.world.snapshot()['tick']+s['delta_ns'];r=self.host.advance(target)
            if r['status']!='REACHED':self._blocked=True;return r # don't repeat a partially committed delta
            return self._done(r)
        self.host.select(s['person'])
        if kind=='observe':return self._done(self.host.scope(s['scope']))
        view=self.host.look();table=view['projects' if s['object']=='project' else 'contracts'];match=table.get(s['id'],{}).get('status')==s['status']
        return self._done({'status':'GOAL_MET'}) if match else {'status':'GOAL_UNMET'}
