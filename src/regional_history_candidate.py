"""Read-only M195 visibility and whole-stock changes on one pinned layout."""
from src.natural import need
from src.multi_domain_geometry_candidate import prepare, observe, overlap
from src.synthetic_geometry_candidate import ints


def _visibility(domains, rect):
    x, y, w, h = rect
    result = {}
    for m, decl, _, _ in domains:
        g = decl['geometry']
        by_id = dict.fromkeys(('land/surface', 'land/soil'), overlap(rect, g['rect']))
        for k, (a, b, _) in g['points'].items():
            by_id[k] = x <= a < x+w and y <= b < y+h
        result[m['identity']] = by_id
    return result


def _direct(prepared, request, cache):
    tick, seqs, rect = request
    domains = prepared[1]
    need(type(tick) is int and tick >= 0, 'common tick')
    key = tuple(ints(rect, 4))
    need(key[2] > 0 and key[3] > 0, 'extent')
    need(type(seqs) is dict and set(seqs) == {m['identity'] for m, *_ in domains}, 'roster')
    if key not in cache:
        cache[key] = _visibility(domains, rect)
    pins, rows = [], []
    for m, _, _, idx in domains:
        ident = m['identity']
        seq = seqs[ident]
        need(type(seq) is int and seq >= 0, 'sequence')
        s = idx.get(seq)
        need(s is not None and s['tick'] == tick, 'missing commit')
        pins.append((ident,seq,s['version'],s['pin'],s['terminal']))
        visible = cache[key][ident]
        rows.extend((ident,z['id'],z['water_ng'],visible.get(z['id'])) for z in s['rows'])
    return pins, rows


def _reference(prepared, request):
    v = observe(prepared, *request)
    pins = [(p['identity'],p['seq'],p['version'],p['state_pin'],p['terminal']) for p in v['pins']]
    rows = [(z['domain_identity'],z['id'],z['water_ng'],
             z['visible'] if z['spatial_support'] else None) for z in v['stocks']]
    return pins, rows


def history(layout, pin, sources, requests, *, direct=False):
    need(type(requests) is tuple and 1 <= len(requests) <= 64, 'request budget')
    prepared = prepare(layout, pin, sources)
    out, cache, previous = [], {}, {}
    for q in requests:
        need(type(q) is tuple and len(q) == 3, 'request')
        pins, rows = _direct(prepared,q,cache) if direct else _reference(prepared,q)
        tick, _, rect = q
        need(not out or tick >= out[-1]['tick'], 'time reversal')
        changes = []
        for ident, key, water, visible in rows:
            old = previous.get((ident,key))
            delta = water-old[0] if old else None
            changed = visible != old[1] if old and visible is not None and old[1] is not None else None
            changes.append((ident,key,water,visible,delta,changed))
            previous[ident,key] = water, visible
        out.append(dict(tick=tick, viewport_nm=tuple(rect), pins=tuple(pins), rows=tuple(changes)))
    return dict(layout_pin=pin, scope='COMMITTED_WHOLE_STOCK_DIFFERENCES_NOT_FLUX',
                pin_columns=('identity','seq','version','state_pin','terminal'),
                columns=('identity','id','water_ng','visible','delta_ng','visibility_changed'),
                frames=tuple(out))
