# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""I73 E018 offline fixed-bed transport, evaluated against closed-form solutions."""
from fractions import Fraction as F
import json
from math import fsum, sqrt
import os
from pathlib import Path
import sys
from types import SimpleNamespace

from run_common import need

TIME = F(32, 1000)
G = 9.81
C = sqrt(G)


def ritter(a, b, t):
    """Integral of h dx (m²) at depth 1 m. Signed distance in flow direction."""
    need(b > a and t > 0, 'reference domain')
    length = C*float(t)
    reservoir = max(0., min(b, -length)-a)
    lo, hi = max(a, -length), min(b, 2*length)
    if hi <= lo:
        return reservoir
    return reservoir + length*((2-lo/length)**3-(2-hi/length)**3)/27


def geometry(scale, fine_right=True, uniform=False):
    need(scale in (1, 2, 4), 'scale')
    center = 2*scale
    refined = {(r, center-int(not fine_right)) for r in range(scale)}
    if uniform:
        refined = set()
    return strip(scale, refined, uniform)


def strip(scale, refined, uniform=False):
    """Use the same physical cut even when peripheral columns change."""
    from src.mixed_exchange_candidate import multistrip_geometry
    center = 2*scale
    m = multistrip_geometry(scale, 4*scale, 1000//scale, refined)
    fine = tuple('/t' in k for k in m.keys)
    col = [int(k.split('c')[1].split('/')[0]) for k in m.keys]
    right = tuple(c >= center for c in col)
    interface, gate = {}, {}
    for k, (i, j, length, frame) in enumerate(m.faces):
        if j is None:
            continue
        if fine[i] != fine[j]:
            interface[k] = (j, i) if fine[i] else (i, j)
        if right[i] != right[j]:
            need((uniform or k in interface) and frame.nx == (1 if right[j] else -1)
                 and frame.ny == 0, 'gate normal')
            gate[k] = int(frame.nx)
    need(sum(F(m.faces[k][2]) for k in gate) == 1 and len(gate) == (scale if uniform else 2*scale)
         and sum(map(F, m.areas)) == 4, 'support')
    return SimpleNamespace(mesh=m, fine=fine, col=col, right=right, gate=gate,
                           interface=interface, scale=scale)


def settlement(grid, start, end, receipts):
    """Verify the whole domain and its right half, including all wall impulses."""
    total = [F()]*4
    wall, right_wall = [F()]*4, [F()]*4
    for k, ((i, j, *_), (l, r, x, y)) in enumerate(
            zip(grid.mesh.faces, receipts, strict=True)):
        need((i, j) == (l, r) and x == y, 'flat bed face')
        if k in grid.gate:
            for n, paid in enumerate(x):
                total[n] += grid.gate[k]*paid
        if j is None:
            need(x[0] == x[3] == 0, 'closed wall')
            for n in (1, 2):
                wall[n] -= x[n]
                if grid.right[i]:
                    right_wall[n] -= x[n]
    for n in range(4):
        delta = [b[n]-a[n] for a, b in zip(start, end, strict=True)]
        need(sum(delta) == wall[n] and sum(d for d, right in zip(delta, grid.right, strict=True)
             if right) == total[n]+right_wall[n], 'crossing payment')
    return total


def simulate(grid, direction, sync, contact=False, *, duration=TIME):
    from src.e018_subcycle import subcycle_bed, uniform_bed_diagnostic
    from window import HydroWindow
    need(direction in (-1, 1), 'direction')
    m, n = grid.mesh, grid.scale
    need(sync or grid.interface, 'mixed grid')
    dt = F(1, 2000) if contact else F(1, 500*n)
    need(isinstance(duration, F) and 0 < duration and 2*C*duration < 2
         and (duration/(2*dt)).denominator == 1, 'time or domain')
    windows = 1 if contact else int(duration/(2*dt))
    bed = (F(),)*len(m.keys)
    initial = []
    for right, area in zip(grid.right, m.areas, strict=True):
        upstream = right == (direction < 0)
        volume = F(area) if upstream or contact else F()
        initial.append((volume, direction*volume if contact else F(), F(),
                        volume if upstream else F()))
    x = tuple(initial)
    total = [F()]*4
    peak = 0.
    for _ in range(windows):
        solver = subcycle_bed if sync else HydroWindow(grid, dt)
        for _ in range(2):
            if grid.interface:
                y, log = solver(m, x, dt, 1, bed, ratio=1)
            else:
                y, log = uniform_bed_diagnostic(m, x, dt, 1, bed)
            row, = log
            peak = max(peak, row[-1])
            for k, v in enumerate(settlement(grid, x, y, row[2])):
                total[k] += v
            need(all(a[0] >= a[3] >= 0 and (contact or a[0] == a[3]) for a in y),
                 'concentration bounds')
            x = y
        if not sync:
            need(solver.correction.keys() == grid.interface.keys(), 'register')
    t = windows*2*dt
    result = dict(cells=len(x), gate_subfaces=len(grid.gate), windows=windows,
                  micro_dt_s=float(dt), peak_cfl=peak, mass_residual=0, tracer_residual=0,
                  momentum_after_walls_residual=[0, 0],
                  gate_tracer_kg=direction*float(total[3]), gate_volume_m3=direction*float(total[0]),
                  gate_normal_momentum_m4_s=float(total[1]))
    if contact:
        # h=1 m, |u|=1 m/s, C_up=1 kg/m³, W=1 m. Walls cannot reach the
        # gate within two stencil updates (at least two parents per side).
        return dict(result, exact_tracer_kg=float(t),
                    tracer_error_kg=float(direction*total[3]-t))
    need(t == duration, 'reference time')
    return score(grid, direction, x, t, result)


def score(grid, direction, x, t, result):
    """Compare final extensive stocks with Ritter using the actual closing grid."""
    n = grid.scale
    need(0 < 2*C*float(t) < 2, 'reference time')
    volumes = [F()]*(4*n)
    for c, state in zip(grid.col, x, strict=True):
        volumes[c] += state[0]
    if direction < 0:
        volumes.reverse()
    errors = []
    for c, value in enumerate(volumes):
        a = c/n-2
        target = ritter(a, a+1/n, t)
        errors.append(abs(float(value)-target))
    # Follow-up after the 256 ms nonmonotone native column result. Aggregate
    # before taking absolute errors. Every band has area 1 m² at every scale.
    common = [float(sum(volumes[c*n:(c+1)*n]))-ritter(c-2, c-1, t) for c in range(4)]
    exact_volume = 8*C*float(t)/27
    exact_momentum = 8*G*float(t)/27
    return dict(result, time_s=float(t), exact_m3=exact_volume, exact_m4_s=exact_momentum,
                common_band_errors_m=common, common_depth_mae_m=fsum(map(abs, common))/4,
                volume_error_m3=result['gate_volume_m3']-exact_volume,
                momentum_error_m4_s=result['gate_normal_momentum_m4_s']-exact_momentum,
                depth_column_mean_abs_m=fsum(errors)/4, depth_column_max_abs_m=max(errors)*n)


def run():
    rows = []
    for n in (1, 2, 4):
        grid = geometry(n)
        for direction in (1, -1):
            for sync in (False, True):
                rows.append(dict(dx_m=1/n, from_fine=direction < 0,
                                 path='sync' if sync else 'I73',
                                 contact=simulate(grid, direction, sync, True),
                                 dam=simulate(grid, direction, sync)))
    # Follow-up control after observing the mixed-grid pressure error trend.
    controls = []
    for n in (1, 2, 4):
        square = geometry(n, uniform=True)
        for direction in (1, -1):
            controls.append(dict(dx_m=1/n, direction=direction,
                                 dam=simulate(square, direction, True)))
    # Second follow-up: same support at fixed later times, before wall arrival.
    later = []
    for n in (1, 2, 4):
        grid = geometry(n)
        square = geometry(n, uniform=True)
        for t in (4*TIME, 8*TIME):
            for direction in (1, -1):
                later.append(dict(dx_m=1/n, direction=direction, path='I73',
                                  dam=simulate(grid, direction, False, duration=t)))
            later.append(dict(dx_m=1/n, direction=1, path='uniform',
                              dam=simulate(square, 1, True, duration=t)))
    return dict(time_followup=later, uniform_followup=controls, cases=rows, scope='Fixed bed 4 m x 1 m synthetic Fan8 strip only',
                independent_physics_solver=False, admission='NOT_ADMITTED')


if __name__ == '__main__':
    sys.path.insert(0, str(Path(os.environ['M1_ROOT'])/'I33/positive'))
    print(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False))
