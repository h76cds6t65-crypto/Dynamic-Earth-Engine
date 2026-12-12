"""Read-only source-native exact time query. Dependencies are commit evidence only."""
from dataclasses import dataclass
from hashlib import sha256
import json
from collections import defaultdict

def packed(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pin(x): return sha256(packed(x)).hexdigest()
def ispin(x): return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def valid_stream(s): return type(s) is tuple and len(s)==4 and all(type(x) is str and bool(x) for x in s) and ispin(s[1])
@dataclass(frozen=True)
class Record:
    stream: tuple
    key: str
    kind: str
    start: int
    end: int
    version: int
    payload_pin: str
    status: str='KNOWN'
    support: str='null'
    support_pin: str=sha256(b'null').hexdigest()
    source_state_pin: str|None=None
    predecessor: str|None=None
    before_pin: str|None=None
    after_pin: str|None=None
    @property
    def identity(self): return self.stream,self.key

def validate(rows):
    rows=tuple(rows); index={}
    for r in rows:
        if type(r) is not Record or not valid_stream(r.stream): raise ValueError('stream')
        if type(r.key) is not str or not r.key or r.identity in index: raise ValueError('duplicate/key')
        if any(type(x) is not int or x<0 for x in (r.start,r.end,r.version)) or r.kind not in ('point','event','interval','commit') or (r.start>=r.end if r.kind in ('interval','commit') else r.start!=r.end): raise ValueError('time/kind')
        if not ispin(r.payload_pin) or r.status not in ('KNOWN','MISSING','QUARANTINED'): raise ValueError('pin/status')
        if type(r.support) is not str or not ispin(r.support_pin) or sha256(r.support.encode()).hexdigest()!=r.support_pin: raise ValueError('support pin')
        try:
            if packed(json.loads(r.support)).decode()!=r.support: raise ValueError('support encoding')
        except (ValueError,TypeError) as e: raise ValueError('support encoding') from e
        if r.source_state_pin is not None and not ispin(r.source_state_pin): raise ValueError('source state pin')
        if r.kind=='commit':
            if r.status!='KNOWN' or not ispin(r.before_pin) or not ispin(r.after_pin): raise ValueError('commit pin')
        elif any(x is not None for x in (r.predecessor,r.before_pin,r.after_pin)): raise ValueError('unproven dependency')
        index[r.identity]=r
    commits=defaultdict(list)
    for r in rows:
        if r.kind=='commit': commits[r.stream].append(r)
    for stream, rs in commits.items():
        rs.sort(key=lambda r:r.version)
        for i,r in enumerate(rs):
            if i==0:
                if r.predecessor is not None: raise ValueError('root predecessor')
            else:
                p=rs[i-1]
                if (r.predecessor,r.version,r.start,r.before_pin,r.support_pin)!=(p.key,p.version+1,p.end,p.after_pin,p.support_pin): raise ValueError('commit dependency')
    return rows

def ordering(r): return (r.start,r.end,r.version,r.kind,r.key)
def matches(r,t): return r.start<=t<r.end if r.kind in ('interval','commit') else r.start==t

def query(rows, requests, *, indexed=False):
    rows=validate(rows)
    groups=defaultdict(list)
    if indexed:
        for r in rows: groups[r.stream].append(r)
    out=[]
    for stream,t in requests:
        if not valid_stream(stream) or type(t) is not int or t<0: raise ValueError('query')
        found=tuple(sorted((r for r in (groups.get(stream,()) if indexed else rows) if r.stream==stream and matches(r,t)),key=ordering))
        out.append(found if found else None)
    return tuple(out)
