"""Offline presentation only. No world, authority or command execution dependency."""
from dataclasses import dataclass
from types import MappingProxyType
import json, re, unicodedata, hashlib
from src.m0 import Rejected, canonical

MAX_BYTES=32768
TOKEN=re.compile(r'\{([a-z_]+)\}')
# Source text, typed parameter names. No arbitrary Python formatting.
_BASE={
 'ui.welcome':'Trusted local sandbox | help | quit | locale en / zh-Hant',
 'ui.help':'Commands: look, map, scope, mode, preview, confirm, receipt; host select/grant/revoke/advance/confirm/checkpoint; locale en / zh-Hant; quit. Use original ASCII commands and JSON fields.',
 'ui.locale':'Display language changed.', 'ui.locale_invalid':'Language pack unavailable; previous language retained.',
 'ui.map_legend':'? unknown; ~ sea; F farm; H house; R road; . vacant; - unregistered',
 'ui.observed':'Public view / operation details', 'ui.step':'Step {step} of {count}',
 'ui.preview_hint':'Enter preview, then confirm. Use quit to stop.', 'ui.next_hint':'Enter next to continue, or quit to stop.',
 'ui.fallback':'Original text (translation unavailable).',
 'status.READY':'Ready for confirmation', 'status.AUTHORIZED':'Authorized', 'status.REVOKED':'Authorization revoked',
 'status.SAVED':'Checkpoint saved', 'status.UNAVAILABLE':'Action unavailable', 'status.BLOCKED':'Blocked',
 'status.REACHED':'Requested time reached', 'status.PARTIAL':'Time advanced partially', 'status.GOAL_MET':'Goal met',
 'status.GOAL_UNMET':'Goal not met', 'status.ACTIVE':'Active', 'status.COMPLETE':'Complete', 'status.CANCELLED':'Cancelled',
 'status.OFFERED':'Offer made', 'status.ACCEPTED':'Accepted', 'status.IN_TRANSIT':'In transit', 'status.DELIVERED':'Delivered',
 'status.WITHDRAWN':'Withdrawn', 'status.EXPIRED':'Expired', 'status.EXITED':'Exited', 'status.STOPPED':'Stopped',
 'status.PENDING':'Pending', 'status.REJECTED':'Rejected', 'status.EXECUTED':'Executed',
}
# Stable namespace keys; source revision binds the entire exact scenario.
_SCENARIOS = {
 'river-valley': ('Two villages: field and trade', (
 "Inspect Alice's own land.", 'Preview and confirm a farm.', 'Advance to the next civil cycle.', 'Check the completed farm.',
 'Offer grain to village B.', 'Accept as Bob (host selects role).', 'Dispatch as Alice.', 'Advance the first delivery interval.',
 'Advance the second delivery interval.', 'Check delivered grain.')),
 'natural-clock': ('Observe an uninhabited world', ('Observe the public clock.', 'Advance the natural simulation.', 'Observe the updated clock.')),
}
for name,(title,steps) in _SCENARIOS.items():
    _BASE[f'content.{name}.title']=title
    for i,s in enumerate(steps,1):_BASE[f'content.{name}.step{i}']=s
BASE=MappingProxyType(_BASE);del _BASE
PARAMS=MappingProxyType({'ui.step':('step','count')})
SCENARIO_HASHES=MappingProxyType({'natural-clock':'9ac5ec7661102ffa35ab7a337205bfe4bf0cb75740a430c4becebee024f6e819','river-valley':'3457977bf99fc685be1078c52bf3cd1bcb85d9b5b578f95690b01b67ca4a4400'})
SOURCE_HASH=hashlib.sha256(canonical({'entries':dict(BASE),'params':dict(PARAMS),'scenario_hashes':dict(SCENARIO_HASHES),'schema':1}).encode()).hexdigest()

def require(ok):
    if not ok:raise Rejected('invalid locale pack or message')
def safe_text(s):
    return type(s) is str and 0<len(s)<=512 and all(unicodedata.category(c) not in ('Cc','Cf','Cs','Zl','Zp') for c in s)
def validate_template(key,s):
    require(safe_text(s));tokens=TOKEN.findall(s);remaining=TOKEN.sub('',s)
    require('{' not in remaining and '}' not in remaining and sorted(tokens)==sorted(PARAMS.get(key,())))
def pairs(items):
    out={}
    for k,v in items:require(k not in out);out[k]=v
    return out

def parse(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES)
    try:
        d=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _:require(False))
        require(type(d) is dict and set(d)=={'schema','locale','source_hash','entries','credit','license'})
        require(type(d['schema']) is int and d['schema']==1 and d['locale']=='zh-Hant' and d['source_hash']==SOURCE_HASH)
        require(safe_text(d['credit']) and d['license']=='MIT' and type(d['entries']) is dict and set(d['entries'])<=set(BASE))
        for k,v in d['entries'].items():validate_template(k,v)
        return d
    except (ValueError,TypeError,UnicodeError,RecursionError):raise Rejected('invalid locale pack or message') from None

@dataclass(frozen=True,slots=True)
class LocalePack:
    raw:bytes
    def __post_init__(self):
        d=parse(self.raw);object.__setattr__(self,'raw',canonical(d).encode())
    def entries(self):return MappingProxyType(json.loads(self.raw)['entries'])

class Display:
    """Trusted in-process presentation state. Atomic validation-before-replacement."""
    def __init__(self):self._entries=MappingProxyType({});self.locale='en'
    def activate(self,locale,raw=None):
        if locale=='en' and raw is None:self._entries=MappingProxyType({});self.locale='en';return
        require(locale=='zh-Hant');p=LocalePack(raw);entries=p.entries();self._entries=entries;self.locale=locale
    def message(self,key,**params):
        require(type(key) is str and safe_text(key))
        require(set(params)==set(PARAMS.get(key,())) and all(type(v) is int and 1<=v<=32 for v in params.values()))
        if key not in BASE:return {'key':key,'text':key,'source':'unknown-key'}
        s=self._entries.get(key,BASE[key]);source='zh-Hant' if key in self._entries else 'en' if self.locale=='en' else 'fallback-en'
        return {'key':key,'text':TOKEN.sub(lambda m:str(params[m[1]]),s),'source':source}
    def present(self,data):
        # Only explicitly allowed top-level fields from an already scoped result.
        status=data.get('status') if type(data) is dict else None
        key='status.'+status if type(status) is str and 'status.'+status in BASE else 'ui.observed'
        out={'message':self.message(key),'data':data}
        if type(data) is dict and type(data.get('map')) is str:out['map_legend']=self.message('ui.map_legend')
        return out

    def content(self,scenario_id,checksum,original,index=None):
        # Check exact scenario revision; never fetch a world or infer unknown text.
        if type(scenario_id) is str and scenario_id in SCENARIO_HASHES and checksum==SCENARIO_HASHES[scenario_id]:
            key=f'content.{scenario_id}.title' if index is None else f'content.{scenario_id}.step{index}'
            if BASE.get(key)==original:return self.message(key)
        return {'key':'content.original','text':original,'source':'original'}
