"""Use I72's exact forced-level events with I73 ordered material runs.

Load the pinned model and I71 first (finite_window.load). The wrapper has its
own genesis and type. Every validation and view uses I72's context for the
current level and bed. A change of level is always a separate epoch.
"""
from compact import reduce_rows, MODEL
from forced_level import ForcedLevel
from resume import need
from src.r02_epoch_ledger import pin

KIND = 'i73-prescribed-level-layer-runs-v1'


class CompactLevel:
    def __init__(self, compact, water):
        self.engine = ForcedLevel(compact.core,water)
        self.base = self.engine.base
        self.context = pin([KIND, MODEL, compact.context, self.engine.context])
        self.initial = self.pack(self.engine.initial)
        self.validate(self.initial)

    def pack(self, state):
        ss = state['system']
        core = ss['core']
        new = dict(core,layers=reduce_rows(core['layers']))
        return dict(state,model=KIND,context=self.context,system=dict(ss,core=new))

    def unpack(self, state):
        need(state['model']==KIND and state['context']==self.context,'level identity')
        layers = state['system']['core']['layers']
        need(all(row[i][0]!=row[i-1][0] for a,b,_ in layers
                 for row in (a,b) for i in range(1,len(row))),'level strata')
        return dict(state,model=self.engine.initial['model'],context=self.engine.context)

    def validate(self,state):
        return self.engine.validate(self.unpack(state))

    def __call__(self,state,kind,q):
        need(type(q) is dict and q.get('opening')==pin(state),'level opening')
        raw = self.unpack(state)
        new,r = self.engine(raw,kind,dict(q,opening=pin(raw)))
        result = self.pack(new)
        self.validate(result)
        return result,r
