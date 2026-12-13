"""Pure batch transition of existing T01/T05 one-level mixed geometry."""
from fractions import Fraction as F
from src.mixed_mesh_candidate import cells, _area2
from src.mixed_remap_candidate import State, split, merge


def remap(rows, cols, side, active, target, *, indexed=False):
    coarse = cells(rows, cols, side, set())
    wanted = cells(rows, cols, side, target)
    active = tuple(active)
    if any(type(s) is not State for s in active):
        raise ValueError('state type')
    ids = {s.key: s for s in active}
    if len(ids) != len(active) or len({s.tick for s in active}) != 1:
        raise ValueError('duplicate or time mismatch')
    old = {(r,c) for r in range(rows) for c in range(cols)
           if f'r{r}c{c}/t0' in ids}
    layout = cells(rows, cols, side, old)
    if set(ids) != set(layout) or any(s.area != F(_area2(layout[k][1]),8000000) for k,s in ids.items()):
        raise ValueError('active ownership or area')
    groups = {}
    if indexed:
        for k,s in ids.items():
            groups.setdefault(layout[k][0], []).append(s)
    out=[]; receipts=[]
    for owner in coarse:
        group=tuple(sorted(groups.get(owner,()) if indexed else
                    (s for k,s in ids.items() if layout[k][0]==owner), key=lambda s:s.key))
        if len(group)==1 and owner not in wanted:
            new,rec=split(group[0],side,F(0)); receipts.append((owner,rec))
        elif len(group)==4 and owner in wanted:
            p,rec=merge(group,side,F(0)); new=(p,); receipts.append((owner,rec))
        else:
            new=group
        out.extend(new)
    if {s.key for s in out} != set(wanted):
        raise ValueError('target ownership')
    return tuple(out),tuple(receipts)
