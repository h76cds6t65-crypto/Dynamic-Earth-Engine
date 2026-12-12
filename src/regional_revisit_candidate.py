"""Pinned read-only returns to the same viewport. No physical flux inference."""
from src.committed_map_candidate import Captured
from src.multi_domain_geometry_candidate import Layout
from src.natural import need
from src.regional_history_candidate import history
from src.synthetic_geometry_candidate import Declaration


def _check_batch(pin, entries):
    need(type(pin) is str and type(entries) is tuple and 1 <= len(entries) <= 64, 'batch')
    base = sources = None
    requests = []
    for item in entries:
        need(type(item) is tuple and len(item) == 3, 'entry')
        layout, current, query = item
        need(type(layout) is Layout and type(layout.payload) is str and
             type(layout.pin) is str and layout.pin == pin, 'expected layout')
        need(type(current) is dict and 2 <= len(current) <= 32, 'sources')
        for key, pair in current.items():
            need(type(key) is str and type(pair) is tuple and len(pair) == 2, 'source')
            for obj, cls in zip(pair, (Declaration, Captured)):
                need(type(obj) is cls and type(obj.payload) is str and type(obj.pin) is str,
                     'typed source')
        if base is None:
            base, sources = layout, current.copy()
        # Check actual immutable contents as well as pins before sharing a preparation.
        need(layout == base and sources == current, 'changed layout or sources')
        need(type(query) is tuple and len(query) == 3, 'request')
        tick, seq, rect = query
        need(type(tick) is int and tick >= 0 and type(seq) is dict and
             type(rect) is list, 'explicit tick, sequence and rectangle')
        need(not requests or requests[-1][0] <= tick, 'time reversal')
        requests.append((tick, seq.copy(), rect.copy()))
    return base, sources, tuple(requests)


def revisits(pin, entries, *, batched=False):
    """Each entry supplies (layout, sources, (tick, sequence map, rectangle))."""
    need(type(batched) is bool, 'batch mode')
    layout, sources, requests = _check_batch(pin, entries)
    if batched:
        frames = history(layout, pin, sources, requests, direct=True)['frames']
    else:
        frames = (history(layout, pin, sources, (q,), direct=True)['frames'][0]
                  for q in requests)
    out, last = [], {}
    for frame in frames:
        rect, tick, pins = frame['viewport_nm'], frame['tick'], frame['pins']
        if out:
            prev = out[-1]
            if tick == prev['tick']:
                need(pins == prev['pins'], 'ambiguous version at same tick')
            else:
                need(all(a[0] == b[0] and a[1] < b[1] and a[2] < b[2] and not a[4]
                         for a, b in zip(prev['pins'], pins, strict=True)), 'version order')
        prior = last.get(rect)
        old = out[prior] if prior is not None else None
        rows = []
        for i, (ident, key, water, visible, _, _) in enumerate(frame['rows']):
            delta = None
            if old is not None:
                before = old['rows'][i]
                need((ident, key) == before[:2] and visible is before[3], 'support changed')
                delta = water-before[2]
            rows.append((ident, key, water, visible, delta))
        last[rect] = len(out)
        out.append(dict(tick=tick, viewport_nm=rect, pins=pins, previous_index=prior,
                        previous_pins=old['pins'] if old is not None else None, rows=tuple(rows)))
    return dict(layout_pin=pin, frames=tuple(out), scope='SAME_RECTANGLE_WHOLE_STOCK_ONLY',
                pin_columns=('identity','seq','version','state_pin','terminal'),
                columns=('identity','id','water_ng','visible','delta_since_visit_ng'))
