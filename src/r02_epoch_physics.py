"""R02-18: fixed-bed physical callback for the R02-17 epoch ledger.
The single local candidate ledger is not the authoritative world. No dynamic bed.
"""
from fractions import Fraction as F
from functools import lru_cache
import json
from src.r02_epoch_ledger import canonical, pin
from src.r02_independent_support import Patch
from src.r02_joint_checkpoint import context, genesis, evolve, unstock, wire, Journal
from src.r02_epoch_remap import transition

MODEL = 'r02-18-fixed-bed-v1@d799e105b62297a629c01fef934c0211e050278c'


def patch_wire(p):
    return [p.name,p.rows,p.cols,p.side,list(p.origin),[list(k) for k in sorted(p.mask)]]


def patches(raw):
    if type(raw) is not list or len(raw)!=2:
        raise ValueError('patch pair')
    out=tuple(Patch(a,b,c,d,tuple(e),frozenset(tuple(k) for k in f)) for a,b,c,d,e,f in raw)
    if canonical([patch_wire(p) for p in out])!=canonical(raw):
        raise ValueError('patch wire')
    return out


def fraction(raw):
    v=F(int(raw[0],16),int(raw[1],16))
    if canonical(wire(v))!=canonical(raw):raise ValueError('fraction wire')
    return v


def state_for(pair,c,x,tick):
    genesis(c,x)  # exact shape and positivity checks
    return dict(model=MODEL,patches=[patch_wire(p) for p in pair],context=c.identity,
                epoch=c.epoch,tick=tick,bed=wire(c.bed),stocks=wire(x))


def initial(pair,c,x):
    if c.epoch!=0:raise ValueError('initial epoch')
    return state_for(pair,c,x,0)


def build(raw):
    p,z,e=json.loads(raw)
    return context(*patches(p),tuple(fraction(v) for v in z),e)


class PhysicalModel:
    def __init__(self, *, cached=False):
        # Cache only immutable geometry/context; never cache physics or receipts.
        self.build=lru_cache(maxsize=4)(build) if cached else build

    def __call__(self,state,kind,req):
        if set(state)!={'model','patches','context','epoch','tick','bed','stocks'} or state['model']!=MODEL:
            raise ValueError('model identity')
        if any(type(state[k]) is not int or state[k]<0 for k in ('epoch','tick')):
            raise ValueError('state clock')
        pair=patches(state['patches'])
        c=self.build(canonical([state['patches'],state['bed'],state['epoch']]))
        if c.identity!=state['context']:raise ValueError('context identity')
        x=unstock(state['stocks']); old=genesis(c,x)
        if req.get('opening')!=pin(state):raise ValueError('stale physical opening')
        if kind=='advance':
            if set(req)!={'dt_ns','opening'}:raise ValueError('advance fields')
            dt=req['dt_ns']
            old['end']=state['tick']
            result=evolve(c,old,pin(old),dt,1)
            y=unstock(result['state'])
            return state_for(pair,c,y,result['end']),dict(physical=result['receipts'],seams=result['seams'],start=state['tick'],end=result['end'])
        if kind!='remap' or set(req)!={'patches','budget','opening'}:
            raise ValueError('remap fields')
        dest=patches(req['patches']);budget=fraction(req['budget'])
        # Reuse the exact R02-16 bridge on an ephemeral genesis at the verified
        # opening stocks. Its local clock is zero; the outer event binds world tick.
        j=Journal(':memory:',c,x)
        try:
            n,y,bridge=transition(pair,dest,j,j.head()[0],budget)
        finally:j.close()
        return state_for(dest,n,y,state['tick']),dict(bridge=bridge,world_tick=state['tick'])
