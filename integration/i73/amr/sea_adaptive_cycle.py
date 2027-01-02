# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Open the published four-parent control, then let SeaFront select at every sync."""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from front import Front, NS, rows, select
from run_front import batch, Bridge, need
from sea_front import SeaCoast, SeaFront, outward_normal
from sea_accounts import selection
from sea_release_cycle import MASK, audit


class Adaptive(Front):
    end = 50*NS
    controller = 'i73-sea-release-control-live-selection-v1'

    def __init__(self, root, *, cached=False):
        self.coast = SeaCoast(root, 1, cached=cached)
        self.initial = dict(self.coast.initial, controller=self.controller, pending=False)

    def plan(self, s):
        from src.r02_epoch_ledger import pin
        need(set(s) == set(self.initial) and s['controller'] == self.controller and
             type(s['pending']) is bool and 0 <= s['tick'] < self.end, 'control state')
        inner = {k:s[k] for k in self.coast.initial}
        patch = self.coast.current(inner)
        decision = None
        if not s['pending']:
            if s['tick'] == 0:
                need(pin(s) == pin(self.initial), 'not native origin')
                target, decision = MASK, dict(preset=True)
            else:
                # Same live shore projection and exact policy as SeaFront.plan.
                def grid(mask):
                    need(mask == patch.grid.mask, 'selection support')
                    return patch.support(frozenset(inner['wet']))
                target, decision = select(SimpleNamespace(factor=1, grid=grid), inner,
                                          oriented=outward_normal)
            if target != s['mask']:
                return 'remap', dict(opening=pin(s), mask=target), inner, decision
        return 'advance', dict(opening=pin(s), dt_ns=NS), inner, decision


def compare_opening(model, db):
    """An independently constructed native SeaCoast prefix, without controller metadata."""
    from src.r02_epoch_ledger import canonical, pin
    state = model.coast.initial
    for seq, (kind, request) in enumerate([('remap', dict(mask=MASK)),
                                           ('advance', dict(dt_ns=NS))], 1):
        state, receipt = model.coast(state, kind, dict(request, opening=pin(state)))
        event = json.loads(db.execute('SELECT body FROM epoch_events WHERE seq=?',(seq,)).fetchone()[0])
        observed = event['receipt']
        observed.pop('selection')
        need(canonical(receipt) == canonical(observed) and
             canonical(state) == canonical({k:event['state'][k] for k in state}), 'preset prefix')
    return pin(state)


def check(model, ledger, head, reference):
    from src.r02_epoch_ledger import pin, token
    from src.r02_epoch_physics import fraction
    db = ledger.db
    opening = compare_opening(model, db)
    totals, reasons = Counter(), Counter()
    residuals = [F() for _ in range(5)]
    changes, choices = [], []
    peak, first = 0., None
    census, extra = Counter(), Counter()
    extra_parents = set()
    by_parent = {}
    first_by_parent = {}
    old = ledger.genesis()
    for raw, in db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
        event = json.loads(raw)
        prev, state = old['state'], event['state']
        receipt = event['receipt'].copy()
        choice = receipt.pop('selection')
        need((choice is None) == prev['pending'] and state['pending'] == (event['kind']=='remap'),
             'one decision per sync')
        stats = audit(model.coast, prev, dict(event,receipt=receipt), residuals)
        if choice is not None and prev['tick']:
            # A plan-only query on the same physical state. Never submit this
            # request to a ledger or import a candidate event into A1.
            probe = dict(prev, controller=reference.controller)
            kind, req, _, observed = reference.plan(probe)
            need(kind==event['kind'] and pin(observed)==pin(choice) and
                 pin(dict(req,opening=pin(prev)))==pin(event['request']), 'SeaFront disagreement')
            selection(prev,state,choice,census)
            choices.append([prev['tick'],pin(choice)])
            reasons.update(reason for _,reason in choice['retained'])
            before, after = [set(map(tuple,s['mask'])) for s in (prev,state)]
            need(rows(before-after) == choice['accepted'] and
                 rows(after-before) == rows(set(map(tuple,choice['marked']))-before-
                                            {tuple(rc) for rc,_ in choice['deferred']}),
                 'decision not applied')
        if event['kind']=='remap':
            diff = dict(preset=MASK) if not prev['tick'] else dict(
                added=rows(after-before), merged=rows(before-after), retained=choice['retained'])
            changes.append(dict(stats, **diff))
            if prev['tick']:
                extra_parents = (extra_parents & after) | (after-before)
        else:
            if extra_parents:
                grid = model.coast.current(prev).grid
                extra['windows'] += 1
                for leaf in receipt['windows']:
                    for fi, co, child, pair, delta in leaf['register']['entries']:
                        pid = grid.parents[grid.model.keys[child]][0]
                        if divmod(pid, 5) not in extra_parents:
                            continue
                        need(grid.interface[fi] == (co,child), 'new child interface')
                        rc = '%d,%d' % divmod(pid,5)
                        here = by_parent.setdefault(rc, Counter())
                        first_seen = first_by_parent.setdefault(rc, {})
                        for bucket in (here,extra):
                            bucket['corrections'] += 1
                            bucket['nonzero_water_corrections'] += int(bool(fraction(delta[0])))
                        ends = leaf['register']['interval_ns'][1:]
                        for t, step in zip(ends, pair, strict=True):
                            for bucket in (here,extra):
                                bucket['payments'] += 1
                            for key,j in [('water',0),('suspension',3),('bed',4),('suspended_carbon',5)]:
                                paid = bool(fraction(step[j]) if j<5 else step[j])
                                for bucket in (here,extra):
                                    bucket[key+'_nonzero'] += int(paid)
                                if paid:
                                    first_seen[key] = min(t, first_seen.get(key,t))
            peak = max(peak,stats.pop('maximum_cfl'))
            totals.update({k:v for k,v in stats.items() if k not in ('cells','kind','end_ns')})
            if first is None and stats['nonzero_suspension']:
                first = event['tick']
        old = event
    need(token(old)==head and not state['pending'] and head[2]==model.end and
         [t for t,_ in choices]==list(range(NS,model.end,NS)) and
         totals['subface_times']==2*totals['corrections'] and len(changes)==head[1], 'coverage')
    need(census['windows']==len(choices) and extra['payments']==2*extra['corrections'], 'coverage')
    if model.end > 50*NS:
        need(all(sum(row[k] for row in by_parent.values()) == v for k,v in extra.items()
                 if k != 'windows'), 'per-parent mismatch')
        detail = dict(by_parent=by_parent, first_nonzero_substep_end_ns=first_by_parent)
    else:
        detail = {}
    return dict(**detail, controller=model.controller, head=head, same_preset_physical_1ms=opening,
                sea_front_plan_checks=census, new_child_coarse_interfaces=extra,
                choices=len(choices), selection_sha256=pin(choices), retained_requests=reasons,
                changes=changes, totals=totals, max_cfl=peak, first_suspension_end_ns=first,
                water_with_pores_solid_carbon_xy_abs_residual=[int(v) for v in residuals],
                final_cells=len(model.coast.current(state).keys), A1_modified=False,
                natural_A1_coarsening=False, formal='NOT_ADMITTED', independent_solver='NOT_RUN')


def run(root):
    model = Adaptive(root, cached=True)
    from src.r02_epoch_ledger import Ledger, token
    from session_ledger import SessionLedger
    with TemporaryDirectory() as tmp, Bridge(root).installed():
        path = Path(tmp)/'isolated.sqlite'
        with closing(SessionLedger(path,model.initial,model)) as ledger:
            early = batch(ledger,token(ledger.genesis()),2)
            full = batch(ledger,early,48)
        other = Adaptive(root,cached=True)
        other_path = Path(tmp)/'restart.sqlite'
        with closing(SessionLedger(other_path,other.initial,other)) as ledger:
            need(batch(ledger,token(ledger.genesis()),2)==early, 'restart opening')
        fresh = Adaptive(root,cached=True)
        with closing(SessionLedger(other_path,fresh.initial,fresh)) as ledger:
            need(batch(ledger,early,48)==full, 'restart head')
        need(path.stat().st_size+other_path.stat().st_size<100_000_000, 'disk budget')
        clean = Adaptive(root)
        with closing(Ledger(other_path,clean.initial,clean)) as ledger:
            need(ledger.db.execute('pragma integrity_check').fetchall()==[('ok',)], 'SQLite')
            ledger.verify(full)
            out = check(clean,ledger,full,SeaFront(root,1))
            return dict(out, prefix_2ms=early, uncached_replay='PASS', restart='PASS')


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True,allow_nan=False))
