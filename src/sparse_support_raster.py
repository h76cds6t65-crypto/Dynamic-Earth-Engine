"""Opt-in exact M176/M186 rasterization of pinned integer rectangles."""
from src.committed_map_candidate import Captured
from src.committed_raster_candidate import grid, SCOPE as SINGLE
from src.multi_domain_geometry_candidate import prepare, observe
from src.multi_domain_raster_candidate import clipped_edges, SCOPE
from src.synthetic_geometry_candidate import verified
from src.natural import need


def _runs(origin, extent, size, start, length):
    """Disjoint [first, stop) runs and exact overlap in size-scaled units."""
    lo = max(0, (start - origin) * size)
    hi = min(extent * size, (start + length - origin) * size)
    if lo >= hi:
        return
    first, left = divmod(lo, extent)
    stop, right = divmod(hi, extent)
    if first == stop:
        yield first, first + 1, hi - lo
        return
    if left:
        yield first, first + 1, extent - left
        first += 1
    if first < stop:
        yield first, stop, extent
    if right:
        yield stop, stop + 1, right


def _layer(g, key, unknown=None):
    x, y, w, h, n, m = key
    a, b, u, v = g['rect']
    rows = [[0] * n for _ in range(m)]
    xs = tuple(_runs(x, w, n, a, u))
    if xs:
        for j, stop, dy in _runs(y, h, m, b, v):
            for i, end, dx in xs:
                area = dx * dy
                fill = [area] * (end - i)
                for r in range(j, stop):
                    rows[r][i:end] = fill
                    if unknown is not None:
                        rest = [q - area for q in unknown[r][i:end]]
                        need(min(rest) >= 0, 'overlapping pixel support')
                        unknown[r][i:end] = rest
    # Anchors can lie outside their own land box, even on an empty window.
    points = {k: [(py-y)*m//h, (px-x)*n//w]
              if x <= px < x+w and y <= py < y+h else None
              for k, (px, py, _) in g['points'].items()}
    return rows, points


def _copy_pixels(rows):
    return [row.copy() for row in rows]


def _copy_anchors(points):
    return {k: None if p is None else p.copy() for k, p in points.items()}


def _layers(domains, key, rect):
    _, _, w, h, n, m = key
    unknown = [[w*h] * n for _ in range(m)]
    layers = []
    for member, decl, _, _ in domains:
        g = decl['geometry']
        rows, points = _layer(g, key, unknown)
        layers.append(dict(domain_identity=member['identity'], land_overlap_numerators=rows,
                           anchor_pixels=points, boundary_segments=clipped_edges(g['rect'], rect)))
    return unknown, layers


def _clone(geometry):
    unknown, layers = geometry
    return _copy_pixels(unknown), [
        dict(layer, land_overlap_numerators=_copy_pixels(layer['land_overlap_numerators']),
             anchor_pixels=_copy_anchors(layer['anchor_pixels']),
             boundary_segments=[dict(s, segment_nm=_copy_pixels(s['segment_nm']))
                                for s in layer['boundary_segments']])
        for layer in layers]


def rasters(layout, pin, sources, requests):
    """Same public shape as M186. Each request revalidates its own tick and roster."""
    need(type(requests) is tuple and 1 <= len(requests) <= 64, 'raster batch count')
    prepared = prepare(layout, pin, sources)
    cache, out = {}, []
    for req in requests:
        need(type(req) is tuple and len(req) == 5, 'raster request')
        tick, sequences, rect, n, m = req
        key = grid(rect, n, m)
        v = observe(prepared, tick, sequences, rect)
        if key in cache:
            unknown, layers = _clone(cache[key])
        else:
            unknown, layers = cache[key] = _layers(prepared[1], key, rect)
        out.append(dict(v, raster_scope=SCOPE, cols=n, rows=m, row_order='south_to_north',
                        registration='half_open_pixel_area', pixel_area_denominator=key[2]*key[3],
                        unknown_numerators=unknown, layers=layers, whole_stocks=True))
    return out


def single(d, c, identity, head, expected_declaration, expected_capture, requests):
    """M176 equivalent for single-domain scaling; no implicit cross-domain joins."""
    need(type(c) is Captured and c.pin == expected_capture, 'expected capture pin')
    p, q = verified(d, c, identity, head, expected_declaration)
    need(type(requests) is tuple and 1 <= len(requests) <= 64, 'raster batch size')
    snapshots = {s['seq']: s for s in q['snapshots']}
    cache, out = {}, []
    owners = ['land/surface', 'land/soil']
    known = set(owners).union(p['geometry']['points'])
    for req in requests:
        need(type(req) is tuple and len(req) == 4, 'raster request')
        seq, rect, n, m = req
        need(type(seq) is int and seq >= 0, 'commit sequence')
        key = grid(rect, n, m)
        s = snapshots.get(seq)
        if s is None:
            out.append(None)
            continue
        if key in cache:
            rows, points = cache[key]
            rows, points = _copy_pixels(rows), _copy_anchors(points)
        else:
            rows, points = cache[key] = _layer(p['geometry'], key)
        out.append(dict(rect=rect.copy(), cols=n, rows=m, row_order='south_to_north',
                        registration='half_open_pixel_area', land_overlap_numerators=rows,
                        pixel_area_denominator=key[2]*key[3], footprint_owners=owners.copy(),
                        anchor_pixels=points, scope=SINGLE, identity=identity, domain=q['domain'].copy(),
                        capture_pin=expected_capture, declaration_pin=expected_declaration,
                        head=head, seq=seq, version=s['version'], tick=s['tick'], state_pin=s['pin'],
                        terminal=s['terminal'], stocks=[dict(z, spatial_support='declared'
                        if z['id'] in known else None) for z in s['rows']],
                        interval_evidence=[z.copy() for z in q['timeline'] if z['seq'] == seq],
                        whole_stocks=True))
    return out
