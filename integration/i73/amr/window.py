"""An atomic 2:1 hydro predictor window with substep local sources and bed.

The pending reservoir is exact and debited as the solver requests water.
Only the coarse hydraulic predictor is frozen. Solid transport and tagged
carbon are always the actual I58 payments, never the preliminary FV tracer.
"""
from fractions import Fraction as F
from types import FunctionType

from run_common import need
from src import e018_subcycle as fv
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import pin


def signed(face,co):
    i,j,left,right = face
    need(co in (i,j) and left[0]==right[0], 'shared water')
    return tuple(-v for v in left[:3]) if i==co else right[:3]


def reflux(grid,x,first,second,direct):
    """Rebuild coarse rows from provisional second-half payments + register.

    Orientation is into the coarse cell. Respect sided momentum. The first
    half has already been paid. Predictor = twice first, correction = actual
    interval minus predictor. The direct FV path is a check, never added.
    """
    rows = [list(v[:3]) for v in x]
    corrections = {}
    for fi,(a,b,face) in enumerate(zip(first,second,grid.mesh.faces,strict=True)):
        i,j = face[:2]
        need(a[:2]==b[:2]==(i,j),'flux identity')
        for cell in (i,j):
            if cell is None or grid.fine[cell]:
                continue
            actual = signed(b,cell)
            provisional = actual
            if fi in grid.interface:
                need(grid.interface[fi][0]==cell and fi not in corrections,'coarse owner')
                provisional = signed(a,cell)
                corrections[fi] = tuple(t-p for t,p in zip(actual,provisional,strict=True))
            for k,v in enumerate(provisional):
                rows[cell][k] += v
    need(corrections.keys()==grid.interface.keys(),'register coverage')
    for fi,delta in corrections.items():
        cell = grid.interface[fi][0]
        for k,v in enumerate(delta):
            rows[cell][k] += v
    # FV suspension here is the preliminary demand only. I58 caps and
    # quantizes the actual suspension together with deposition downstream.
    result = tuple(y if fine else (*v,y[3]) for v,y,fine in zip(rows,direct,grid.fine,strict=True))
    need(result==direct,'reflux differs from unique face settlement')
    return result,corrections


class HydroWindow:
    def __init__(self,grid,step):
        self.grid = grid
        self.step = step
        self.start = None
        self.first = None
        self.correction = None

    def rates(self,mesh,current,bed,g,*,ghosts):
        if self.start is None:
            self.start = current
        u = tuple(now if flag else old for now,old,flag in
                  zip(current,self.start,self.grid.fine,strict=True))
        return fv.bed_rates(mesh,u,bed,g,ghosts=ghosts)

    def __call__(self,mesh,x,dt,steps,bed,*,ratio):
        need(mesh is self.grid.mesh and steps==ratio==1 and dt==self.step and
             self.correction is None and len(bed)==len(x) and
             all(type(v) is F for v in bed),'subcycle dispatch')
        y,log = fv._subcycle(mesh,x,dt,1,1,tuple(map(float,bed)),bed_rate_fn=self.rates)
        # Conservative bound for the whole predictor interval, including
        # every coarse cell, with no change to the original CFL limit.
        need(2*log[0][-1]<=.4,'macro CFL')
        if self.first is None:
            self.first = log[0][2]
        else:
            y,self.correction = reflux(self.grid,x,self.first,log[0][2],y)
        return y,log


def paid(grid,r):
    """Gross actual transfers in coarse-inward convention, indexed by face."""
    carbon = dict(r['carbon_payments'])
    need(len(carbon)==len(r['carbon_payments']),'duplicate tag')
    by_face = {}
    for key,i,j,c,d,_,w in r['solid']:
        if key[:2] not in ('T:','B:'):
            continue
        fi = int(key[2:])
        if fi not in grid.interface:
            continue
        co,child = grid.interface[fi]
        amount = fraction(w)
        need({i,j}=={co,child} and (fi,c) not in by_face and c==d==int(key[0]=='T')
             and amount>=0 and bool(amount)==(key in carbon),'material ownership')
        direction = 1 if j==co else -1
        by_face[fi,c] = (direction*amount,direction*carbon.get(key,0))
    return by_face


def registers(grid,start,step,receipts,corrections):
    """One row per physical subface over the complete pair of time slices."""
    need(len(receipts)==2 and corrections.keys()==grid.interface.keys(),'incomplete window')
    by_step = [paid(grid,r) for r in receipts]
    entries = []
    for fi,(co,child) in grid.interface.items():
        values = []
        for n,(r,ledger) in enumerate(zip(receipts,by_step,strict=True)):
            i,j,left,right = r['faces'][fi]
            need((i,j)==grid.mesh.faces[fi][:2] and left[0]==right[0] and
                 left[3]==right[3],'subface identity')
            v = signed((i,j,tuple(map(fraction,left)),tuple(map(fraction,right))),co)
            sediment,tag_s = ledger.get((fi,1),(F(0),0))
            bed,tag_b = ledger.get((fi,0),(F(0),0))
            need(sediment==(1 if j==co else -1)*fraction(left[3]),'duplicate or missing sediment')
            values.append((*v,sediment,bed,tag_s,tag_b))
        corr = tuple(b-a for a,b in zip(*values,strict=True))
        need(corr[:3]==corrections[fi],'register amount')
        entries.append([fi,co,child,wire(values),wire(corr[:3])])
    return dict(topology=grid.identity,interval_ns=[start,start+step,start+2*step],
                entries=entries)


def advance(grid,state,dt,audit):
    need(dt%2==0 and grid.interface,'integral half-step and mixed support required')
    step = dt//2
    model = grid.model
    window = HydroWindow(grid,F(step,10**9))
    # Bind only this invocation of the pinned generated kernel. Nothing
    # is installed into the ancestor module or another ledger instance.
    original = type(model.core).__call__
    need(original.__globals__['subcycle_bed'] is fv.subcycle_bed,'I65 binding')
    step_fn = FunctionType(original.__code__,
                           dict(original.__globals__,subcycle_bed=window),
                           original.__name__,original.__defaults__,original.__closure__)
    old = state
    records = []
    for _ in range(2):
        inner = model.inner(old)
        closed,r = step_fn(model.core,inner,'advance',dict(opening=pin(inner),dt_ns=step))
        new = model.wrap(closed)
        need(new['tick']==old['tick']+step,'micro clock')
        audit(model,old,new,r)
        records.append(r)
        old = new
    register = registers(grid,state['tick'],step,records,window.correction)
    return old,dict(micro=records,register=register)
