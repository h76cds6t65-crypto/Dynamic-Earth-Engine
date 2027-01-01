# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Preflight for a prescribed sea mask. Does not change live selection or any gate."""
from collections import Counter
from fractions import Fraction as F
import json
import os
from pathlib import Path

from front import NS
from clock_front import ClockFront,check_tree
from inventory import audit_leaf,seam_faces
from run_common import need
from worker import Bridge


def support(m):
    """Necessary condition, not a prediction of a nonzero transfer.

    A Front run starts unrefined. contacts can add only parents of a shore
    face. transfer.remap enforces inherited sea flags. Retention never adds
    new parents. Thus every selected parent lies in this fixed upper bound.
    This argument does not apply to a future free, moving sea mask.
    """
    grid = m.coast.grid(frozenset())
    need(m.initial['mask']==[] and not grid.interface,'native origin only')
    n = 5*m.coast.factor

    def rc(i):
        return divmod(grid.parents[grid.model.keys[i]][0],n)

    eligible = set()
    for i,j,*_ in grid.mesh.faces:
        if j is not None and grid.model.sea[i]!=grid.model.sea[j]:
            eligible.update((rc(i),rc(j)))
    pairs = [tuple(rc(i) for i in grid.mesh.faces[k][:2]) for k in seam_faces(grid)]
    need(len(pairs)==n and len(set(pairs))==n,'native partition')
    touched = [p for p in pairs if any(k in eligible for k in p)]
    return dict(factor=m.coast.factor,shore_parents=len(eligible),
                shore_columns=sorted({c for _,c in eligible}),
                seam_columns=sorted({c for p in pairs for _,c in p}),
                seam_faces=len(pairs),potential_contacts=len(touched),
                mixed_seam_possible='UNRESOLVED' if touched else 'IMPOSSIBLE_ON_FIXED_SUPPORT')


def control(root,m):
    """Isolated E017/E018 hardware-independent control, never a Front event.

    Refine one whole native column west of the partition from the original
    physical origin. Check every paid microstep and its register.
    """
    from src.r02_epoch_ledger import pin
    coast = m.coast
    n = 5*coast.factor
    target = [[r,n//2-1] for r in range(n)]
    s = coast.initial
    with Bridge(root).installed():
        b,_ = coast(s,'remap',dict(opening=pin(s),mask=target))
        grid = coast.grid(frozenset(map(tuple,target)))
        c,r = coast(b,'advance',dict(opening=pin(b),dt_ns=NS))
    patch,total,nonzero = Counter(),Counter(),Counter()
    intervals = check_tree(0,dict(r,selection=None))
    peak = 0
    seen = set()
    for interval,entry in zip(intervals,r['windows'],strict=True):
        peak = max(peak,audit_leaf(grid,entry,interval,seen,seam_faces(grid),
                                   patch,total,nonzero,[F(0)]*5))
    need(c['tick']==NS and total['patch_boundary_times']==patch['mixed_slots']==4*n*len(intervals)
         and nonzero['patch_water']==patch['mixed_water_nonzero']>0,'control seam')
    return dict(scope='separate prescribed west stripe, one physical window only',
                end_ns=c['tick'],mixed_slots=patch['mixed_slots'],
                nonzero=nonzero['patch_water'],peak_micro_cfl=peak,rejected=r['rejected'])


if __name__=='__main__':
    root = Path(os.environ['M1_ROOT']).resolve()
    result = []
    for f in (1,2,4):
        m = ClockFront(root,f)
        row = support(m)
        if not row['potential_contacts']:
            row['separate_control'] = control(root,m)
        result.append(row)
    print(json.dumps(result,sort_keys=True,indent=2))
