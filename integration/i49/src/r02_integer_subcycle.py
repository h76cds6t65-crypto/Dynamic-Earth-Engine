"""Opt-in R02 E018 two-step shadow stock + I48 carbon/morph ledger.
One shared face receipt per microstep; no coarse provisional flux/reflux.
Bed geometry held for the window, then existing bed/pore source stage.
"""
from fractions import Fraction as F
from src.e018_subcycle import subcycle_bed, hydro
from src.r02_epoch_morph import unpack, state_for, encode
from src.r02_epoch_ledger import pin
from src.r02_nonflat_feedback import _advance
from src.r02_stitched_morph import audit_regions
from src.r02_joint_checkpoint import context
from src.mixed_shear_candidate import Material
from src.r02_integer_solid_epoch import IntegerSolidEpoch, transport, initial, check, carrier_map

MODEL='i49-r02-solid-subcycle-v1'


def physical_step(s,dt_ns,ratio):
    if type(dt_ns) is not int or dt_ns<=0 or dt_ns%2 or s['tick']+dt_ns>=2**63 or type(ratio) is not int or ratio not in (1,2):raise ValueError('subcycle clock/ratio')
    pair,m,x,b,p,d=unpack(s);dt=F(dt_ns,2*10**9)
    audit={}
    def hydraulic(mesh,stocks,step,heights):
        moved,log=subcycle_bed(mesh,stocks,step,2,heights,ratio=ratio)
        fine=tuple('/t' in k for k in mesh.keys)
        if log[0][0]!=stocks or log[0][1]!=log[1][0] or log[1][1]!=moved:raise ArithmeticError('shadow stock continuity')
        start=hydro(mesh,stocks);mid=hydro(mesh,log[0][1]);end=hydro(mesh,moved)
        expected=tuple(mid[i] if f or ratio==1 else start[i] for i,f in enumerate(fine))
        if log[0][3]!=expected or log[1][3]!=end:raise ArithmeticError('hydro refresh')
        # Shared mixed face register: sum actual paid mass receipts once.
        mixed=[]
        for fi,(i,j,*_) in enumerate(mesh.faces):
            if j is None or fine[i]==fine[j]:continue
            l=[row[2][fi][2] for row in log];r=[row[2][fi][3] for row in log]
            if any(a[0]!=b[0] or a[3]!=b[3] for a,b in zip(l,r,strict=True)):raise ArithmeticError('mixed face mass')
            mixed.append((fi,i,j,sum(a[0] for a in l),sum(a[3] for a in l)))
        audit.update(ratio=ratio,microsteps=2,coarse_count=fine.count(False),fine_count=fine.count(True),mixed=encode(mixed),nonzero_mixed_steps=sum(bool(l[0] or l[3]) for row in log for i,j,l,r in row[2] if j is not None and fine[i]!=fine[j]),coarse_mid_changes=sum(not f and a!=b for f,a,b in zip(fine,start,mid)),max_cfl=max(row[-1] for row in log))
        return moved,log
    result=_advance(m,x,b,p,d,dt,Material(),True,True,False,hydraulic=hydraulic)
    region=audit_regions(context(*pair,result[6],s['epoch']),(x,b,p),result)
    return state_for(pair,s['epoch'],s['tick']+dt_ns,*result[:3],d),dict(physical=encode(result),audit=region,sync=audit,start=s['tick'],end=s['tick']+dt_ns,epoch=s['epoch'],context=s['context'])


def genesis(physical,tags):return dict(initial(physical,tags),model=MODEL)


class SubcycleEpoch:
    def __call__(self,s,kind,q):
        if set(s)!={'model','physical','carbon','initial_carbon_ng'} or s['model']!=MODEL or q.get('opening')!=pin(s):raise ValueError('subcycle opening')
        old=s['physical'];tags=s['carbon'];check(tags,carrier_map(old)[2]);total=s['initial_carbon_ng']
        if type(total) is not int or total!=sum(map(sum,tags.values())):raise ValueError('opening inventory')
        if kind=='remap':
            base=dict(s,model='i48-r02-solid-ng-v1');n,r=IntegerSolidEpoch()(base,kind,dict(q,opening=pin(base)))
            return dict(n,model=MODEL),r
        if kind!='advance' or set(q)!={'opening','dt_ns','ratio'}:raise ValueError('subcycle fields')
        n,r=physical_step(old,q['dt_ns'],q['ratio']);out,paid=transport(old,n,tags,r)
        if sum(map(sum,out.values()))!=total:raise ArithmeticError('closing carbon')
        return dict(s,physical=n,carbon=out),dict(physical=r,carbon=dict(payments=paid))
