# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Select reversible parents from a requested region on a synchronized live state.

This policy proposes an ordinary R02 remap. It cannot commit stock changes,
modify the solver, or grant a tolerance. The ledger still checks every move.
"""
from coastal_amr import DRIVER, decode
from run_common import need


def _water_mismatch(grid,keys,x):
    """Necessary rejection only. Equal positive areas imply identical re-split volumes."""
    area = grid.parents[keys[0]][1]
    if area <= 0 or any(grid.parents[k][1] != area for k in keys[1:]):
        return False
    first = x[grid.index[keys[0]]][0]
    return any(x[grid.index[k]][0] != first for k in keys[1:])


def request(model, state, wanted):
    from src.r02_epoch_ledger import pin
    from transfer import SUB, redistribute, restrict
    n = 5*model.factor
    active = decode(state['mask'],n)
    target = decode(wanted,n)
    need(target <= active, 'coarsening can only select active parents')
    need(state['driver']==DRIVER and state['tick']==state['physical']['tick']
         and type(state['epoch']) is int and state['epoch']>=0, 'driver or clock')
    grid = model.grid(active)
    s = state['physical']
    x,beds = grid.model.validate(s)
    selected = {r*n+c for r,c in target}
    blocked = {}

    # A failed inverse must retain this parent's complete fine description.
    for pid in sorted(selected):
        keys = grid.groups[pid]
        need(len(keys)==8,'Fan8 group')
        # Validation has already run. This cannot admit a parent or skip debt checks.
        if _water_mismatch(grid,keys,x):
            blocked[pid] = 'physical'
            continue
        area = sum(grid.parents[k][1] for k in keys)
        weights = {k:grid.parents[k][1]/area for k in keys}
        rows = {k:(x[grid.index[k]],beds[grid.index[k]],s['carbon'][k]) for k in keys}
        try:
            restrict(rows,weights)
        except ValueError as e:
            if str(e) not in ('lossy coarsening: retain fine cells','integer child capacity'):
                raise
            blocked[pid] = 'physical'

    # Only a collapsing geometric support needs a representable inverse.
    # An internal edge disappears. A shared edge remains split if either
    # neighbour remains fine. Avoid greedy order dependence on pair conflicts.
    pairs = []
    for identity,parts in grid.debtmap.items():
        p = identity[1]
        amounts = [s['debts'].get(k,0) for _,_,k in parts]
        if not any(amounts):
            continue
        if len(identity)==5:
            need(identity[2]==p,'radial face')
            if p in selected:
                blocked.setdefault(p,'internal remainder')
            continue
        need(len(identity) in (2,3),'unknown payment support')
        total = sum(amounts)
        if total<SUB and amounts==redistribute(total,parts):
            continue
        if len(identity)==2:
            if p in selected:
                blocked.setdefault(p,'local remainder')
        else:
            pairs.append((p,identity[2]))
    active_ids = {r*n+c for r,c in active}
    keep = active_ids - (selected - blocked.keys())
    for p,q in pairs:
        if p not in keep and q not in keep:
            for i in (p,q):
                if i in selected:
                    blocked.setdefault(i,'shared remainder')
    allowed = selected - blocked.keys()
    report = dict(accepted=[list(divmod(i,n)) for i in sorted(allowed)],
                  retained=[[list(divmod(i,n)),why] for i,why in sorted(blocked.items())])
    if not allowed:
        return None,report
    mask = [list(divmod(i,n)) for i in sorted(active_ids-allowed)]
    return dict(opening=pin(state),mask=mask),report


def commit(ledger, head, wanted):
    """Use the original admission path. No epoch or write on an empty plan."""
    body = ledger.verify(head)
    cmd,report = request(ledger.model,body['state'],wanted)
    if cmd is None:
        return head,report
    return ledger.commit(head,'remap',cmd),report
