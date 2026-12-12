"""M184 support, M199 single-flux evolution, explicit wall and temporal controls."""
from collections import deque
from math import fsum, hypot

from src.mixed_affine_candidate import prepare, step
from tools.experiment_m0r184_slope import G, H, T, metrics
from tools.experiment_m0r199_affine import (
    KINDS, SLOPES, audit, field, fixture, main, paired, signature,
)


def expand(mesh, steps):
    cells = {i for i, j, _, _ in mesh.faces if j is None}
    for _ in range(2*(steps-1)):
        add = set()
        for i, j, _, _ in mesh.faces:
            if j is not None:
                if i in cells:
                    add.add(j)
                if j in cells:
                    add.add(i)
        cells.update(add)
    return cells


def distances(mesh):
    adj = [[] for _ in mesh.keys]
    d = [-1]*len(adj)
    queue = deque()
    for i, j, _, _ in mesh.faces:
        if j is None:
            if d[i] == -1:
                d[i] = 0
                queue.append(i)
        else:
            adj[i].append(j)
            adj[j].append(i)
    while queue:
        i = queue.popleft()
        for j in adj[i]:
            if d[j] == -1:
                d[j] = d[i]+1
                queue.append(j)
    assert min(d) >= 0
    return d


def reach(mesh, steps, ix):
    d = distances(mesh)
    affected = expand(mesh, steps)
    assert affected == {i for i, v in enumerate(d) if v <= 2*(steps-1)}
    return dict(affected=len(affected), core_hits=len(affected.intersection(ix)),
                min_core_distance=min(d[i] for i in ix), radius=2*(steps-1))


def evolve(st, initial, s, duration, prescribed=None):
    u, t, log = initial, 0., []
    while t < duration:
        target = duration if prescribed is None else duration*(len(log)+1)/prescribed
        r = step(st, u, s, target-t)
        check = audit(st.mesh, u, s, r)
        dt = r[0]
        assert len(log) < 100 and t+dt > t
        if prescribed is not None:
            assert dt == target-t
        log.append(dict(check, receipt=signature(r)))
        t += dt
        u = r[2]
    assert t == duration and (prescribed is None or len(log) == prescribed)
    # Separate cumulative endpoint balance over the entire domain.
    def total(values, k):
        return fsum(v[k]*a for v, a in zip(values, st.mesh.areas))
    closure = [total(u, 0)-total(initial, 0)]
    for k in (1, 2):
        impulse = fsum(z[key][k-1] for z in log for key in ('bed','wall'))
        closure.append(total(u, k)-total(initial, k)-impulse)
    assert max(map(abs, closure)) <= 1e-12
    return u, dict(steps=log, residual=closure, final=signature(u))


def slope_case(n, kind, s):
    args, p = fixture(n, kind)
    st = prepare(*args)
    u = field(p, s, 'uniform')
    end, record = evolve(st, u, s, T)
    q = tuple(-G*H*a*T for a in s)
    report, ix = metrics(p, st.mesh, end, q)
    wall = reach(st.mesh, len(record['steps']), ix)
    return dict(record, slope=s, n=n, kind=kind, reference=q, metrics=report, wall=wall)


def screen(group):
    assert [v['n'] for v in group] == [8, 16, 32]
    error = [v['metrics']['q_error'] for v in group]
    valid = all(v['wall']['core_hits'] == 0 for v in group)
    strict = error[0] > error[1] > error[2]
    relative = group[-1]['metrics']['relative_q_error']
    return dict(kind=group[0]['kind'], slope=group[0]['slope'], valid=valid,
                native_q_errors=error, strict=strict, finest_relative=relative,
                passed=valid and strict and relative <= .25)


def time_check(s, varying):
    args, p = fixture(16, 'mixed')
    st = prepare(*args)
    a, b = (.01, -.005) if varying else (0., 0.)
    t = .005
    ax, ay = -G*(s[0]+a), -G*(s[1]+b)
    # Exact affine cell means directly from integer polygon vertices.
    u = tuple((H+fsum(a*x+b*y for x, y in poly)/(len(poly)*2000), 0., 0.)
              for _, poly in p.values())
    truth = []
    for h, _, _ in u:
        depth = h-.5*(a*ax+b*ay)*t*t
        truth.append((depth, depth*ax*t, depth*ay*t))
    rows = []
    for steps in (1, 2, 4):
        end, log = evolve(st, u, s, t, steps)
        _, ix = metrics(p, st.mesh, end, (H*ax*t, H*ay*t))
        wall = reach(st.mesh, steps, ix)
        assert wall['core_hits'] == 0
        def err(indices):
            return fsum(st.mesh.areas[i]*hypot(*(end[i][k]-truth[i][k] for k in indices))
                        for i in ix)/4.
        rows.append(dict(log, wall=wall, h=err((0,)), q=err((1, 2))))
    decrease = {key:rows[0][key] > rows[1][key] > rows[2][key] for key in ('h', 'q')}
    return dict(slope=s, varying=varying, decreasing=decrease, rows=rows)


def lake(s):
    args, p = fixture(16, 'mixed')
    st = prepare(*args)
    u = field(p, s, 'lake')
    end, log = evolve(st, u, s, T)
    drift = max(abs(x-y) for a, b in zip(u, end) for x, y in zip(a, b))
    assert drift <= 1e-12
    return dict(log, slope=s, drift=drift)


def science():
    cases, screens = [], []
    for slope in SLOPES:
        for kind in KINDS:
            group = [slope_case(n, kind, slope) for n in (8, 16, 32)]
            screens.append(screen(group))
            cases.extend(group)
    checks = [time_check(s, varying) for s in SLOPES for varying in (False, True)]
    lakes = list(map(lake, SLOPES))
    all_runs = cases+lakes+[row for test in checks for row in test['rows']]
    steps = [step for run in all_runs for step in run['steps']]
    return dict(screens=screens, passed=sum(v['passed'] for v in screens),
                temporal=[{k:v for k,v in row.items() if k!='rows'} |
                          {'errors':[(r['h'],r['q']) for r in row['rows']]} for row in checks],
                lake_drift=max(r['drift'] for r in lakes),
                max_residual=max(abs(x) for r in all_runs for x in r['residual']),
                max_courant=max(r['courant'] for r in steps), min_h=min(r['min_h'] for r in steps),
                wall_hits=sum(c['wall']['core_hits'] for c in cases),
                runs=len(all_runs), steps=len(steps), outputs=dict(cases=cases, time=checks, lake=lakes))


def cost():
    args, _ = fixture(32, 'mixed')
    mesh = prepare(*args).mesh
    def work(mode):
        if mode == 'expand':
            return [expand(mesh, k) for k in range(1, 8)]
        d = distances(mesh)
        return [{i for i, v in enumerate(d) if v <= 2*k} for k in range(7)]
    return dict(paired(work, 'expand', 'bfs'), n=32, affected_counts=list(map(len, work('bfs'))))


if __name__ == '__main__':
    main(science, cost)
