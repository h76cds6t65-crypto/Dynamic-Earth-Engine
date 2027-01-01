# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Joint E017/E018 test on the original 4 x 1 m strip. No production writes."""
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import os

from e018_reference import strip, settlement, score
from run_common import need, preflight
from resume import environment, model_args

MODEL = 'i73-e017-e018-ritter-control-v1'
END = 32_000_000


def prepare():
    environment()
    preflight(model_args(Path(os.environ['M1_ROOT']).resolve(), 1))


class FixedBed:
    """Adapter for transfer.remap. Exact FV passive tracer, no active bed channels."""
    def __init__(self, mesh, context, source):
        self.keys = mesh.keys
        self.surface = SimpleNamespace(source=source)
        self.level = F()
        self.sea = (False,)*len(mesh.keys)
        self.datum = self.target = (F(),)*len(mesh.keys)
        self.context = context
        self.initial = dict(model=MODEL)
        self.empty = dict(layers=[[[], [], ['0x0', '0x1']] for _ in self.keys],
                          carbon={k: [0, 0] for k in self.keys}, debts={})

    def pack(self, x, tick):
        from src.r02_joint_checkpoint import wire
        return dict(deepcopy(self.empty), model=MODEL, context=self.context, tick=tick, stocks=wire(x))

    def validate(self, state):
        from src.r02_joint_checkpoint import unstock
        from src.r02_epoch_ledger import canonical
        x = unstock(state['stocks'])
        need(len(x) == len(self.keys) and type(state['tick']) is int and
             0 <= state['tick'] <= END and all(v == tracer and v >= 0 and (v or not (a or b)) for v, a, b, tracer in x)
             and canonical(state) == canonical(self.pack(x, state['tick'])), 'fixed strip state')
        return x, (((), (), F()),)*len(x)


@lru_cache(maxsize=48)
def layout(n, columns):
    from src.r02_epoch_ledger import pin
    need(columns == tuple(sorted(set(columns))) and
         all(type(c) is int and 0 <= c < 4*n for c in columns), 'column mask')
    mask = frozenset((r, c) for c in columns for r in range(n))
    grid = strip(n, mask, uniform=not columns)
    keys = grid.mesh.keys
    source = pin([MODEL, n])
    context = pin([source, list(columns), keys])
    grid.model = FixedBed(grid.mesh, context, source)
    grid.factor, grid.side, grid.mask = n, 1000//n, mask
    grid.index = {k: i for i, k in enumerate(keys)}
    grid.identity = context
    grid.debtmap = {}
    groups = defaultdict(list)
    grid.parents = {}
    for key, area, c in zip(keys, grid.mesh.areas, grid.col, strict=True):
        pid = int(key.split('c')[0][1:])*(4*n)+c
        groups[pid].append(key)
        grid.parents[key] = pid, F(area)
    grid.groups = {pid: tuple(keys) for pid, keys in groups.items()}
    need(set(groups) == set(range(4*n*n)), 'parent support')
    return grid


def parents(grid, x):
    """Mechanical energy and stocks are compared locally, not just globally."""
    from sea_energy import mechanical
    out = {}
    for pid, keys in grid.groups.items():
        accum = [F()]*7
        for k in keys:
            area = grid.parents[k][1]
            row = x[grid.index[k]]
            potential = mechanical((row[0], F(), F()), F(), area)
            for i, value in enumerate((area, *row, potential,
                                       mechanical(row[:3], F(), area)-potential)):
                accum[i] += value
        out[pid] = tuple(accum)
    return out


def remesh(old, new, core):
    from transfer import remap
    from src.r02_epoch_ledger import pin
    before = pin(core)
    changed, r = remap(old, new, core)
    delta = {row*(4*old.factor)+c for row, c in old.mask ^ new.mask}
    need(before == pin(core) == r['history'] and pin(changed) == r['closing']
         and r['tick'] == core['tick'] == changed['tick']
         and r['before'] == old.identity and r['after'] == new.identity
         and r['quadrants_verified'] == 4*len(delta)
         and r['parents'] == [[i, old.groups[i], new.groups[i]] for i in sorted(delta)],
         'transition ownership')
    need(parents(old, old.model.validate(core)[0]) ==
         parents(new, new.model.validate(changed)[0]), 'local remap budget')
    return changed, r


def check_pairs(grid, receipts, corrections):
    """Recover one directed coarse credit, including the actual tracer on each subface."""
    from window import signed
    need(len(receipts) == 2 and all(len(rows) == len(grid.mesh.faces) for rows in receipts)
         and corrections.keys() == grid.interface.keys(), 'register coverage')
    rows = []
    for k, (owner, child) in grid.interface.items():
        pair = []
        for faces in receipts:
            row = faces[k]
            need(row[:2] == grid.mesh.faces[k][:2] and row[2] == row[3] and
                 {owner, child} == set(row[:2]), 'subface owner')
            tracer = row[2][3] * (1 if owner == row[1] else -1)
            pair.append((*signed(row, owner), tracer))
        correction = tuple(y-x for x, y in zip(*pair, strict=True))
        need(correction[:3] == corrections[k] and correction[3] == correction[0],
             'subface correction')
        rows.append((k, owner, child, pair, correction))
    return rows


def window(grid, core, half_ns):
    from src.r02_joint_checkpoint import wire
    from window import HydroWindow
    dt = F(half_ns, 10**9)
    bed = (F(),)*len(grid.mesh.keys)
    solve = HydroWindow(grid, dt)
    x, _ = grid.model.validate(core)
    receipts, gates, cfl = [], [], []
    for _ in range(2):
        y, log = solve(grid.mesh, x, dt, 1, bed, ratio=1)
        row, = log
        need(row[:2] == (x, y) and all(v == tracer and v >= 0 for v, _, _, tracer in y),
             'transport bounds')
        gates.append(settlement(grid, x, y, row[2]))
        receipts.append(row[2])
        cfl.append(row[-1])
        x = y
    reg = check_pairs(grid, receipts, solve.correction)
    tick = core['tick']
    return grid.model.pack(x, tick+2*half_ns), dict(
        grid=grid.identity, interval_ns=[tick, tick+half_ns, tick+2*half_ns],
        gates=wire(gates), cfl=cfl, faces=wire(receipts), register=wire(reg))


class Trial:
    """At most one regrid per accepted boundary. Controller reads only current stocks."""
    def __init__(self, n, direction, track):
        from src.r02_epoch_ledger import pin
        need(type(n) is int and n in (1, 2, 4) and type(direction) is int and
             direction in (-1, 1) and type(track) is bool, 'experiment')
        self.n, self.direction, self.track = n, direction, track
        self.half = 2_000_000//n
        self.gate = 2*n
        self.end_col = 4*n-1 if direction == 1 else 0
        self.key = pin([MODEL, n, direction, track, END])
        grid = layout(n, ())
        x = []
        for right, a in zip(grid.right, grid.mesh.areas, strict=True):
            h = F(a) if right == (direction == -1) else F()
            x.append((h, F(), F(), h))
        self.initial = dict(trial=self.key, tick=0, epoch=0, pending=False, columns=[],
                            core=grid.model.pack(x, 0))

    def decide(self, state):
        from src.r02_epoch_ledger import pin
        t = state['tick']
        need(state['trial'] == self.key and t == state['core']['tick'] and
             type(t) is int and 0 <= t < END and t % (2*self.half) == 0 and
             type(state['epoch']) is int and 0 <= state['epoch'] <= 1+t//(2*self.half)
             and type(state['pending']) is bool, 'trial clock')
        cols = tuple(state['columns'])
        grid = layout(self.n, cols)
        x, _ = grid.model.validate(state['core'])
        if not t and not state['pending']:
            need(not cols and not state['epoch'] and pin(state) == pin(self.initial), 'origin')
        else:
            need(self.gate in cols and self.gate-1 not in cols and state['epoch'] >= 1,
                 'reference cut')
            if state['epoch'] == 1:
                need(set(cols) == {self.gate, self.end_col}, 'opening layout')
        target = set(cols)
        action = 'hold'
        if not state['pending']:
            if not t:
                target = {self.gate, self.end_col}
                action = 'opening'
            elif t == 2*self.half:
                candidate = layout(self.n, (self.gate,))
                try:
                    remesh(grid, candidate, state['core'])
                except ValueError as exc:
                    if str(exc) != 'lossy coarsening: retain fine cells':
                        raise
                    action = 'retain_nonuniform'
                else:
                    target.remove(self.end_col)
                    action = 'release'
            elif self.track:
                wet = {c for c, row in zip(grid.col, x, strict=True) if row[0] > 0}
                # Only refine a still dry column touching the wet support.
                for c in wet:
                    nxt = c+self.direction
                    if 0 <= nxt < 4*self.n and nxt not in wet and nxt != self.gate-1:
                        target.add(nxt)
                if target != set(cols):
                    action = 'follow'
        if target != set(cols):
            return 'remap', dict(opening=pin(state), columns=sorted(target)), action
        return 'advance', dict(opening=pin(state), dt_ns=2*self.half), action

    def __call__(self, state, kind, req):
        from src.r02_epoch_ledger import canonical
        planned, expected, action = self.decide(state)
        need(planned == kind and canonical(req) == canonical(expected), 'stale or unexpected action')
        grid = layout(self.n, tuple(state['columns']))
        if kind == 'remap':
            new = layout(self.n, tuple(req['columns']))
            core, r = remesh(grid, new, state['core'])
            return dict(state, core=core, columns=req['columns'], pending=True,
                        epoch=state['epoch']+1), dict(r, action=action)
        core, r = window(grid, state['core'], self.half)
        return dict(state, core=core, pending=False, tick=core['tick']), dict(r, action=action)
