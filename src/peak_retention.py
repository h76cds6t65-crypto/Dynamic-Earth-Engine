"""Exact, ordered whole-command temporal summaries; no new physics."""
from dataclasses import dataclass
from fractions import Fraction
import hashlib,json
from src.transect_observation import Window,rebin

PIN='3fbec4784e2c388c60befd90d495b3abfe28f0d4e7fbd69288bb9b99dac4282a'
def need(ok,msg):
    if not ok: raise ValueError(msg)
def integer(x): return type(x) is int
@dataclass(frozen=True)
class Peak:
    rate: Fraction
    ties: tuple # (before version, after version, start ns, end ns)
@dataclass(frozen=True)
class Span:
    source: str
    first: int
    last: int
    start: int
    end: int
    masses: tuple
    count: int
    water: Peak|None
    sediment: Peak|None
    events: tuple # version endpoints, tick, level, gross external reconciliation

def winner(a,b):
    if a is None: return b
    if b is None: return a
    if a.rate>b.rate: return a
    if b.rate>a.rate: return b
    return Peak(a.rate,a.ties+b.ties)

def merge(a,b):
    need(a.source==b.source and a.last==b.first and a.end==b.start,'source/version/time gap or overlap')
    return Span(a.source,a.first,b.last,a.start,b.end,tuple(x+y for x,y in zip(a.masses,b.masses)),a.count+b.count,winner(a.water,b.water),winner(a.sediment,b.sediment),a.events+b.events)

def leaf(t,source=PIN):
    a,b,s,e=(t[k] for k in ('before_version','after_version','start_ns','end_ns'))
    need(all(map(integer,(a,b,s,e))) and a>=0 and b==a+1 and 0<=s<=e,'invalid version/time')
    if t['command']=='sea_level':
        q=t['external_reconciliation']; need(s==e and not t['native'] and t['interval'] is None and q['tick_ns']==s,'invalid event')
        v=tuple(q[k] for k in ('level_mm','water_in_ng','water_out_ng','sediment_out_ng'))
        need(all(map(integer,v)) and min(v[1:])>=0,'invalid event stock')
        return Span(source,a,b,s,e,(0,0,0,0),0,None,None,((a,b,s,*v),))
    need(t['command']=='step' and e>s and t['external_reconciliation'] is None,'invalid step')
    ws=[Window(r['start_ns'],r['end_ns'],tuple(r['water_ng']),tuple(r['sediment_ng'])) for r in t['native']]
    q=t['interval']; total=Window(q['start_ns'],q['end_ns'],tuple(q['water_ng']),tuple(q['sediment_ng']))
    need(rebin(ws,[s,e])==[total],'incomplete or mismatched native windows')
    def peak(which):
        rates=[Fraction(getattr(w,which)[0]-getattr(w,which)[1],1000*(w.end_ns-w.start_ns)) for w in ws]; m=max(rates)
        return Peak(m,tuple((a,b,w.start_ns,w.end_ns) for w,r in zip(ws,rates) if r==m))
    return Span(source,a,b,s,e,(*total.water_ng,*total.sediment_ng),len(ws),peak('water_ng'),peak('sediment_ng'),())

def fold(leaves):
    need(bool(leaves),'empty span'); out=leaves[0]
    for x in leaves[1:]: out=merge(out,x)
    return out

class Index:
    def __init__(self,leaves):
        need(bool(leaves),'empty index'); self.first=leaves[0].first; self.last=leaves[-1].last; self.nodes={}
        def build(lo,hi):
            if hi-lo==1: x=leaves[lo-self.first]
            else:
                m=(lo+hi)//2;x=merge(build(lo,m),build(m,hi))
            need(x.first==lo and x.last==hi,'invalid index coverage'); self.nodes[lo,hi]=x; return x
        build(self.first,self.last)
    def query(self,lo,hi):
        need(integer(lo) and integer(hi) and self.first<=lo<hi<=self.last,'invalid version range')
        def visit(a,b):
            if lo<=a and b<=hi:return self.nodes[a,b]
            m=(a+b)//2
            if hi<=m:return visit(a,m)
            if lo>=m:return visit(m,b)
            return merge(visit(a,m),visit(m,b))
        return visit(self.first,self.last)

def record(x):
    def p(z):return None if z is None else {'rate_kg_s':[z.rate.numerator,z.rate.denominator],'supports':[list(t) for t in z.ties]}
    dt=x.end-x.start
    def rate(i):
        if dt==0:return None
        f=Fraction(x.masses[i]-x.masses[i+1],1000*dt);return [f.numerator,f.denominator]
    return dict(source=x.source,first=x.first,last=x.last,start=x.start,end=x.end,masses=list(x.masses),count=x.count,water=p(x.water),sediment=p(x.sediment),events=[list(t) for t in x.events],mean_water=rate(0),mean_sediment=rate(2))
def encode(x):return (json.dumps(record(x),sort_keys=True,separators=(',',':'))+'\n').encode()
def restore(raw,expected_sha,source,last,tick):
    need(hashlib.sha256(raw).hexdigest()==expected_sha,'checkpoint digest mismatch')
    d=json.loads(raw);need(d['source']==source and d['last']==last and d['end']==tick,'checkpoint endpoint mismatch')
    def p(z):return None if z is None else Peak(Fraction(*z['rate_kg_s']),tuple(map(tuple,z['supports'])))
    x=Span(d['source'],d['first'],d['last'],d['start'],d['end'],tuple(d['masses']),d['count'],p(d['water']),p(d['sediment']),tuple(map(tuple,d['events'])))
    need(encode(x)==raw,'noncanonical checkpoint');return x
