"""R02-23: exact per-parent coarsening screen, not an automatic AMR policy."""
from dataclasses import replace
from fractions import Fraction as F
from src.r02_epoch_morph import unpack, support, remap
from src.r02_epoch_remap import groups
from src.r02_nonflat_feedback import bed_geometry


def screen(state, budget, *, fast=True):
    if type(budget) is not F or budget<0 or type(fast) is not bool:
        raise ValueError('screen budget/flag')
    pair,m,x,b,p,d=unpack(state)
    polys,_=support(pair)
    parents=groups(polys,True)
    geo=bed_geometry(m,b,d)
    values=dict(zip(m.keys,zip(d,(g[0] for g in geo)),strict=True))
    rows=[]
    for i,patch in enumerate(pair):
        for r,c in sorted(patch.mask):
            owner=f'{patch.name}:r{r}c{c}'
            dest=tuple(replace(v,mask=v.mask-{(r,c)}) if j==i else v for j,v in enumerate(pair))
            # Exact rejection only; no successful remap bypasses its full audit.
            if fast and sum(len(v.mask) for v in dest)>0 and len({values[k] for k in parents[owner]})!=1:
                rows.append((owner,'heterogeneous bed/datum merge',None));continue
            try:
                result=remap(pair,dest,x,b,p,d,budget)
            except ValueError as e:
                if str(e) not in ('heterogeneous bed/datum merge','surface energy budget','mixed mesh required'):
                    raise
                rows.append((owner,str(e),None))
            else:rows.append((owner,'eligible',result[-1]['loss']))
    return tuple(rows)
