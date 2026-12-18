"""Independent genesis, same I65 arithmetic, spatial I72 carbon, normalized strata.

A run here is only a material class and an exact mass. Never normalize a
different schema (in particular, layers with provenance or age) this way.
"""
from fractions import Fraction as F
from itertools import groupby
from operator import itemgetter

from resume import need
from spatial_carbon import fresh

MODEL = 'i73-uniform-spatial-carbon-layer-runs-v1'


def runs(group):
    result = []
    for item in group:
        need(type(item) is tuple and len(item)==2, 'layer schema')
        mat,v = item
        need(type(mat) is int and 0<=mat<3 and type(v) is F and v>0, 'invalid layer')
        if result and result[-1][0]==mat:
            result[-1] = (mat,result[-1][1]+v)
        else:
            result.append(item)
    return tuple(result)


def reduce_rows(rows):
    from src.r02_epoch_physics import fraction
    from src.r02_joint_checkpoint import wire
    out = []
    for a,b,p in rows:
        groups = []
        for group in (a,b):
            if all(group[i][0]!=group[i-1][0] for i in range(1,len(group))):
                groups.append(group)
            else:
                groups.append(wire(runs((k,fraction(v)) for k,v in group)))
        out.append([*groups,p])
    return out


def projection(ref, state):
    """Independent exact projection for region-by-region physical comparisons."""
    from src.r02_joint_checkpoint import wire
    _, beds = ref.validate(state)
    def group(row):
        return tuple((key,sum((v for _,v in members),F(0)))
                     for key,members in groupby(row,key=itemgetter(0)))
    return dict(state, layers=wire([(group(a),group(b),p) for a,b,p in beds]))


class Compact:
    def __init__(self, root, factor):
        from_base, self.core, self.origin = fresh(root,factor)
        from src.r02_epoch_ledger import pin
        self.context = pin([MODEL,self.origin,self.core.initial['context']])
        self.initial = self.wrap(self.core.initial)
        self.validate(self.initial)
        self.legacy_carbon_ng = from_base.carbon0

    def __getattr__(self,key):
        return getattr(self.core,key)

    def inner(self,s):
        need(s['model']==MODEL and s['context']==self.context, 'compact context')
        need(all(group[i][0]!=group[i-1][0] for a,b,_ in s['layers']
                 for group in (a,b) for i in range(1,len(group))), 'noncanonical run')
        return dict(s,model=self.core.initial['model'],context=self.core.initial['context'])

    def wrap(self,s):
        return dict(s,model=MODEL,context=self.context,layers=reduce_rows(s['layers']))

    def validate(self,s):
        return self.core.validate(self.inner(s))

    def __call__(self,s,kind,q):
        from src.r02_epoch_ledger import pin
        need(kind=='advance' and type(q) is dict and set(q)=={'opening','dt_ns'}
             and q['opening']==pin(s), 'compact request')
        state = self.inner(s)
        closed,r = self.core(state,kind,dict(opening=pin(state),dt_ns=q['dt_ns']))
        return self.wrap(closed),r
