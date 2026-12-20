"""Isolated R02 ledger adapter. Start at exactly the approved I73 physical origin."""
from functools import lru_cache
from compact import Compact, MODEL as UNIFORM
from resume import environment, model_args
from run_common import source, load_audit, need

DRIVER = 'i73-e017-e018-fan8-window-v1'
MIXED = 'i73-mixed-fan8-layer-runs-v1'


class Mixed(Compact):
    """Reuse the actual I65 mixed branch and the I73 layer projection."""
    def __init__(self,template,native,mask):
        from src.r02_epoch_ledger import pin
        self.origin = template.origin
        self.core = type(template.core)(native,mask)
        self.context = pin([DRIVER,template.context,self.core.initial['context']])
        self.initial = self.wrap(self.core.initial)
        self.validate(self.initial)

    def wrap(self,state):
        return dict(super().wrap(state),model=MIXED)

    def inner(self,state):
        need(state['model']==MIXED,'mixed model')
        return super().inner(dict(state,model=UNIFORM))


def decode(mask, n):
    need(type(mask) is list and all(type(row) is list and len(row)==2 and
         all(type(i) is int and 0<=i<n for i in row) for row in mask),'invalid mask')
    result = frozenset(map(tuple,mask))
    need(len(result)<n*n and mask==[list(t) for t in sorted(result)],'noncanonical mask')
    return result


class CoastalAMR:
    def __init__(self,root,factor):
        environment()
        need(type(factor) is int and factor in (1,2,4),'resolution')
        self.factor = factor
        base = self.base = Compact(root,factor)
        from src.r02_epoch_ledger import pin
        a = model_args(root,factor)
        self.audit,_ = load_audit(a.overlay/'test_bounded.py')
        # Derive native tags only from the authenticated I73 time-zero state.
        native = source(a.source,factor)
        groups = base.surface.mapping['groups']
        native['carbon'] = [base.initial['carbon'][groups[i][0]][:] for i in range(len(groups))]
        native['initial_carbon_ng'] = base.carbon0
        need(pin(native)==base.surface.source,'unbound native material input')
        self.native = native
        self.grid = lru_cache(maxsize=6)(self._grid)
        self.initial = dict(driver=DRIVER,mask=[],epoch=0,tick=0,physical=base.initial)

    def _grid(self,mask):
        from transfer import Support
        model = Mixed(self.base,self.native,mask) if mask else self.base
        return Support(model,self.factor,mask)

    def __call__(self,s,kind,q):
        from src.r02_epoch_ledger import pin
        from transfer import remap
        need(type(s) is dict and set(s)==set(self.initial) and s['driver']==DRIVER
             and type(s['epoch']) is int and s['epoch']>=0 and type(s['tick']) is int
             and s['tick']==s['physical']['tick'], 'driver identity')
        need(type(q) is dict and q.get('opening')==pin(s),'stale request')
        g = self.grid(decode(s['mask'],5*self.factor))
        old = s['physical']
        if kind=='remap':
            need(set(q)=={'opening','mask'},'remap command')
            target = self.grid(decode(q['mask'],5*self.factor))
            state,receipt = remap(g,target,old)
            return dict(s,physical=state,mask=q['mask'],epoch=s['epoch']+1),receipt
        need(kind=='advance' and set(q)=={'opening','dt_ns'},'advance command')
        dt = q['dt_ns']
        need(type(dt) is int and 0<dt<=10**6 and s['tick']+dt<=10**9,'time bound')
        if g.mask:
            from window import advance
            state,receipt = advance(g,old,dt,self.audit)
        else:
            state,receipt = g.model(old,'advance',dict(opening=pin(old),dt_ns=dt))
            self.audit(g.model,old,state,receipt)
        need(state['tick']==s['tick']+dt,'synchronization')
        return dict(s,physical=state,tick=state['tick']),receipt
