# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""One-process disposable witnesses. Never expose a comparator as a production writer."""
from contextlib import closing, nullcontext
from fractions import Fraction as F
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
import sys
from unittest.mock import patch
from tempfile import TemporaryDirectory

from parallel_replay import ro
from run_sea_front import NS, SeaFront, seal
from sea_energy import PIN, coverage, need, q
from sea_face_cycle import Trace, grouped
from sea_face_energy import TOL
from sea_release_cycle import SeaCoast, MASK, audit, proposal
from worker import Bridge

HERE = Path(__file__).resolve().parents[1]


def sync_class(original):
    from src import e018_subcycle as fv

    class Synchronous(original):
        def rates(self, mesh, current, bed, g, *, ghosts):
            self.start = current
            return super().rates(mesh, current, bed, g, ghosts=ghosts)

        def __call__(self, mesh, x, dt, steps, bed, *, ratio):
            paid = super().__call__(mesh, x, dt, steps, bed, ratio=ratio)
            need(paid == fv.subcycle_bed(mesh, x, dt, steps, bed, ratio=1),
                 'single rate witness mismatch')
            return paid

    return Synchronous


class Pairs(Trace):
    def __init__(self):
        super().__init__()
        self.by_face = {}

    def compare(self, grid, start, k, actual, predicted, fresh, first):
        super().compare(grid, start, k, actual, predicted, fresh, first)
        need(k not in self.by_face, 'more than one window')
        self.by_face[k] = (first, actual, fresh)


def measure(coast, old, state, receipt, face):
    event = dict(kind='advance', state=state, tick=state['tick'], epoch=state['epoch'],
                 receipt=receipt)
    residual = [F()] * 5
    check = audit(coast, old, event, residual)
    need(check['microsteps'] == 2 and not receipt['rejected'], 'split window')
    trace = Pairs()
    trace(coast, old, event)
    need(trace.entries == check['corrections'] and face in trace.by_face, 'coverage')
    first, second, _ = trace.by_face[face]
    energy = sum(grouped(coast, state).values()) - sum(grouped(coast, old).values())
    parts = {k: fsum(half[0]['J'][k] for half in trace.parts)
             for k in ('interior', 'wall', 'temporal', 'change')}
    result = dict(first_J=first, second_J=second, pair_J=first+second,
                  face_budget_J=parts, resolved_surface_change_J=float(energy),
                  nonface_remainder_J=float(energy)-parts['change'],
                  paired_positive_over_line=len(trace.pairs), corrections=trace.entries,
                  max_cfl=check['maximum_cfl'], budget_absolute_errors=list(map(float, residual)))
    return result, trace.by_face


def compare(model, old, request, fixture, expected=None):
    import window
    from src.r02_epoch_ledger import canonical, pin
    coast = model.coast if isinstance(model, SeaFront) else model
    prior = json.loads((HERE / ('sea_face_'+fixture+'_results.json')).read_bytes())
    ref = prior['second_excess']['paired_first']
    face = ref['face']
    need(old['tick'] + NS//2 == ref['start_ns'] and request['opening'] == pin(old), 'opening')
    raw = canonical(old)
    original = window.HydroWindow
    runs = []
    for context in (nullcontext(), patch.object(window, 'HydroWindow', sync_class(original))):
        with context:
            state, record = model(old, 'advance', request)
            if expected is not None and not runs:
                need(canonical([state, record]) == canonical([expected['state'], expected['receipt']]),
                     'sealed A1 transition')
            r = {k: v for k, v in record.items() if k != 'selection'}
            check, pairs = measure(coast, old, state, r, face)
            need(canonical(old) == raw and pin(old) == request['opening'], 'input changed')
            runs.append((state, r['windows'][0], check, pairs))
    need(window.HydroWindow is original, 'dispatch leak')
    (a, u, base, p), (b, v, sync, s) = runs
    need(base['pair_J'] == ref['combined_J'] and base['pair_J'] > TOL, 'prior counterexample')
    need(p.keys() == s.keys() and all(p[k][0] == s[k][0] and p[k][2] == s[k][1]
         for k in p), 'first or synchronous face differs')
    need(canonical(u['micro'][0]) == canonical(v['micro'][0]) and
         canonical(u['basin'][0]) == canonical(v['basin'][0]) and
         u['micro'][1]['rain'] == v['micro'][1]['rain'] and
         u['register']['interval_ns'] == v['register']['interval_ns'], 'changed common inputs')
    left, right = u['micro'][1], v['micro'][1]
    differences = [sum(abs(q(x[k])-q(y[k])) for x, y in
                       zip(a['physical']['stocks'], b['physical']['stocks'], strict=True))
                   for k in range(4)]
    need(a['mask'] == b['mask'] == old['mask'], 'changed support')
    return dict(opening_ns=old['tick'], face=face, kind=ref['level'], baseline=base, sync=sync,
                paired_faces=len(p), matching_first_half=True, matching_second_rain=True,
                second_paid_faces_changed=sum(x != y for x, y in
                    zip(left['faces'], right['faces'], strict=True)),
                second_solid_receipts_identical=canonical(left['solid']) == canonical(right['solid']),
                wet_set_identical=set(a['wet']) == set(b['wet']),
                end_stock_L1=dict(zip(('surface_m3','qx_m4_s','qy_m4_s','suspended_kg'),
                                      map(float, differences), strict=True)))


def topology(receipt, active):
    """Project only changed parent IDs from a validated disposable control."""
    changed = {}
    for pid, before, after in receipt['parents']:
        need(type(pid) is int and 0 <= pid < 25 and pid not in changed and
             sorted([len(before), len(after)]) == [1, 8] and
             (pid in active) == (len(before) == 8), 'remap ownership')
        changed[pid] = len(after)
    need(receipt['quadrants_verified'] == 4*len(changed), 'quadrant coverage')
    return sorted(active.symmetric_difference(changed))


def preset(coast):
    from batch_ledger import BatchLedger
    from src.r02_epoch_ledger import pin, token
    prior = json.loads((HERE/'sea_release_cycle_results.json').read_bytes())
    frames = [dict(tick_ns=0, fan8=[], cells=25)]
    with TemporaryDirectory() as temp, closing(BatchLedger(
            Path(temp)/'control.sqlite', coast.initial, coast)) as ledger:
        head = token(ledger.genesis())
        for seq, action in enumerate(('remap', 'advance', 'remap', 'advance'), 1):
            old = ledger.verify(head)['state']
            request = dict(opening=pin(old), dt_ns=NS)
            if seq == 1:
                request = dict(opening=pin(old), mask=MASK)
            if seq == 3:
                request, report = proposal(coast, old)
                need(report == prior['decision'], 'release decision')
            head = ledger.commit(head, action, request)
            event = ledger.verify(head)
            need(audit(coast, old, event, [F()]*5) == prior['events'][seq-1], 'control')
            if seq == 2:
                control = compare(coast, old, request, 'cycle', event)
            if action == 'remap':
                frame = topology(event['receipt'], set(frames[-1]['fan8']))
                count = len(event['state']['physical']['stocks'])
                need(count == 25+7*len(frame) and frame == sorted(
                    5*r+c for r, c in event['state']['mask']), 'frame mismatch')
                frames.append(dict(tick_ns=event['tick'], fan8=frame, cells=count))
        need(list(head) == prior['head_at_2ms'], 'control head')
    return control, frames


def run(base, manifest):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest() == PIN, 'source')
    doc = json.loads(raw)
    coverage(doc)
    rec = doc['worlds']['A1']
    folder, root = base/'A1'/'world', base/'root'
    trust = rec['writer']['sha256']
    path, meta = seal(folder, trust)
    need(meta == rec['world'] and meta['windows'] == 816, 'A1 prefix')
    coast = SeaCoast(root, 1, cached=True)
    front = SeaFront(root, 1, cached=True)
    from src.r02_epoch_ledger import canonical
    with Bridge(root).installed(), closing(ro(path)) as db:
        control, frames = preset(coast)
        # The writer pins the entire SQLite file. Only the remap and its next
        # event are re-derived, using their real predecessor.
        events = []
        for n, h, body in db.execute('SELECT seq,hash,body FROM epoch_events '
                                     'WHERE seq BETWEEN 176 AND 178 ORDER BY seq'):
            e = json.loads(body)
            need(n == len(events)+176 == e['seq'] and sha256(body.encode()).hexdigest() == h
                 and (not events or e['prior'] == events[-1][0]), 'event binding')
            events.append((h, e))
        (_, prev), (_, remap), (_, event) = events
        need(remap['kind'] == 'remap' and event['kind'] == 'advance', 'pair type')
        old, r = front(prev['state'], 'remap', remap['request'])
        need(canonical([old, r]) == canonical([remap['state'], remap['receipt']]), 'remap')
        real = compare(front, old, event['request'], 'front', event)
    need(seal(folder, trust) == (path, meta), 'archive changed')
    return dict(preset=control, preset_topology=frames, A1=real, A1_rederived=[177,178], diagnostic_J=TOL,
                full_replay=False, full_energy='NOT_RUN', admission='NOT_ADMITTED')


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(), Path(sys.argv[2])), indent=2,
                     sort_keys=True, allow_nan=False))
