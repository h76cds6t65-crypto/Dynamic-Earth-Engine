"""Offline fully wet planar FV. Continuous affine bed, zero datum at each face."""
from dataclasses import dataclass
from math import fsum, isfinite

from src.mixed_exchange_candidate import Geometry, geometry, ghost, signal
from src.mixed_flux_candidate import _state, rotated
from src.mixed_mesh_candidate import cells, edge_index


@dataclass(frozen=True, slots=True)
class Stencil:
    mesh: Geometry
    centers: tuple
    weights: tuple
    edges: tuple


def _weights(i, adj, points):
    x, y = points[i]
    rows = [(j, points[j][0]-x, points[j][1]-y) for j in adj]
    xx = fsum(a*a for _, a, b in rows)
    xy = fsum(a*b for _, a, b in rows)
    yy = fsum(b*b for _, a, b in rows)
    det = xx*yy - xy*xy
    if not isfinite(det) or det <= 1e-12*(xx+yy)**2:
        raise ValueError('insufficient independent neighbours')
    return tuple((j, (yy*a-xy*b)/det, (xx*b-xy*a)/det) for j, a, b in rows)


def prepare(rows, cols, side_mm, refined):
    """All entries are local to this exact tiling. No bed, state or clock cached."""
    mask = frozenset(refined)
    mesh = geometry(rows, cols, side_mm, mask)
    p = cells(rows, cols, side_mm, mask)
    points = tuple(tuple(sum(v[k] for v in poly)/(2000*len(poly)) for k in (0, 1))
                   for _, poly in p.values())
    adj = [[] for _ in points]
    edges = []
    for (i, j, _, _), owners in zip(mesh.faces, edge_index(p).values(), strict=True):
        key, a, b = owners[0]
        if key != mesh.keys[i] or (None if j is None else mesh.keys[j]) != (
                owners[1][0] if len(owners) == 2 else None):
            raise ArithmeticError('face indexing')
        if j is not None:
            adj[i].append(j)
            adj[j].append(i)
        edges.append(((a[0]+b[0])/4000, (a[1]+b[1])/4000,
                      (b[0]-a[0])/2000, (b[1]-a[1])/2000))
    weights = tuple(_weights(i, row, points) for i, row in enumerate(adj))
    return Stencil(mesh, points, weights, tuple(edges))


def _trace(v, center, grad, edge):
    h, qx, qy = v
    x, y, dx, dy = edge
    a, b = grad
    mid = h + a*(x-center[0]) + b*(y-center[1])
    change = a*dx + b*dy
    if not (isfinite(mid) and isfinite(change) and mid > .5*abs(change)):
        raise ValueError('fully wet face required')
    return (mid, qx*(mid/h), qy*(mid/h)), change


def step(stencil, state, slope, limit, *, g=9.81, cfl=.35):
    """One CFL-limited step. Returns dt, Courant number, state and signed ledger."""
    mesh = stencil.mesh
    u = tuple(tuple(_state(v)) for v in state)
    sx, sy = slope
    if (len(u) != len(mesh.keys) or any(v[0] <= 0 for v in u)
            or not all(map(isfinite, (sx, sy, g, cfl, limit)))
            or g <= 0 or limit <= 0 or not 0 < cfl <= .35):
        raise ValueError('wet state, slope, gravity or time bound')
    grad = [(fsum((u[j][0]-h)*a for j, a, _ in row),
             fsum((u[j][0]-h)*b for j, _, b in row))
            for (h, _, _), row in zip(u, stencil.weights, strict=True)]
    speeds = [[] for _ in u]
    fluxes = []
    for (i, j, length, f), edge in zip(mesh.faces, stencil.edges, strict=True):
        left, dl = _trace(u[i], stencil.centers[i], grad[i], edge)
        if j is None:
            right, dr = ghost(left, f), dl
        else:
            right, dr = _trace(u[j], stencil.centers[j], grad[j], edge)
        m, x, y = rotated(left, right, f, g)
        if j is None and m != 0:
            raise ArithmeticError('wall mass flux')
        pressure = g*(dl*dl+dr*dr)/48
        fluxes.append((i, j, length, m, x+f.nx*pressure, y+f.ny*pressure))
        speed = length*max(signal(left, f, g), signal(right, f, g))
        speeds[i].append(speed)
        if j is not None:
            speeds[j].append(speed)
    rate = max(fsum(row)/a for row, a in zip(speeds, mesh.areas))
    if not isfinite(rate) or rate <= 0:
        raise ArithmeticError('invalid CFL rate')
    dt = min(limit, cfl/rate)
    if dt <= 0:
        raise ArithmeticError('zero time step')
    delta = [[] for _ in u]
    wall, transfers = [], []
    for i, j, length, m, x, y in fluxes:
        scale = dt*length
        v = (scale*m, scale*x, scale*y)
        neg = (-v[0], -v[1], -v[2])
        delta[i].append(neg)
        if j is None:
            wall.append(neg)
        else:
            delta[j].append(v)
        transfers.append((i, j, v))
    bed = [(0., -dt*g*h*a*sx, -dt*g*h*a*sy) for (h, _, _), a in zip(u, mesh.areas)]
    result = []
    for v, a, ds, force in zip(u, mesh.areas, delta, bed):
        ds.append(force)
        next_v = tuple(v[k] + fsum(d[k] for d in ds)/a for k in range(3))
        if _state(next_v)[0] <= 0:
            raise ArithmeticError('step leaves wet domain')
        result.append(next_v)
    def impulse(rows):
        return tuple(fsum(v[k] for v in rows) for k in (1, 2))
    return dt, dt*rate, tuple(result), tuple(transfers), impulse(wall), impulse(bed)
