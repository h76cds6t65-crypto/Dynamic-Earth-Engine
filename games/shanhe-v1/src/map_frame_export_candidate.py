"""Read-only export of one privileged schema19 view as a map frame. No runtime writes, no player view."""
from fractions import Fraction
from src.m0 import digest
from src.micro_world_map import require

FORMAT = 'map-frame-v1'
AUDIENCE = 'privileged-diagnostic'
UNITS = dict(elevation_mm='mm', ocean='bool', depth_mm='mm', elevation_delta_mm='mm', concentration_kg_m3='kg/m3', bed_solid_ng='ng')


def number(pair, places):
    """Rounded display copy of an exact ratio. The exact strings stay beside it."""
    return None if pair is None else round(float(Fraction(int(pair[0]), int(pair[1]))), places)


def frame(view, *, flux=None, audience=AUDIENCE):
    """Turn micro_world_map.project() output, and optionally the matching interval flux, into a frame."""
    require(audience == AUDIENCE, 'player frames must be filtered by player_access before export')
    require(view.get('format') == 'schema19-diagnostic-map-v1' and view.get('synthetic') is True, 'view format')
    g = view['grid']; rows, cols = g['rows'], g['cols']; cells = view['cells']
    require([c['id'] for c in cells] == [f'r{r}c{c}' for r in range(rows) for c in range(cols)], 'row-major cells')
    fields = dict(
        elevation_mm=dict(unit='mm', values=[c['elevation_mm'] for c in cells]),
        ocean=dict(unit='bool', values=[bool(c['ocean']) for c in cells]),
        depth_mm=dict(unit='mm', values=[number(c['depth_mm'], 2) for c in cells], exact=[list(c['depth_mm']) for c in cells]),
        elevation_delta_mm=dict(unit='mm', values=[c['elevation_delta_mm'] for c in cells]),
        concentration_kg_m3=dict(unit='kg/m3', values=[number(c['concentration_kg_m3'], 3) for c in cells], exact=[None if c['concentration_kg_m3'] is None else list(c['concentration_kg_m3']) for c in cells]),
        bed_solid_ng=dict(unit='ng', values=[c['bed_solid_ng'] for c in cells]))
    out = dict(format=FORMAT, synthetic=True, audience=AUDIENCE, identity=dict(view['identity']), version=view['version'], tick_ns=view['tick_ns'],
               grid=dict(rows=rows, cols=cols, side_mm=g['side_mm'], order='row-major', config_hash=g['config_hash']), ids=[c['id'] for c in cells],
               sea_level_mm=view['sea_level_mm'], fields=fields, flux=None, ledger=dict(view['ledger']), unavailable=list(view['unavailable']), scope=view['scope'],
               source=dict(state_hash=view['source_hash'], comparison_hash=view['comparison_hash'], view_hash=digest(view), flux_hash=None))
    if flux is not None:
        require(flux.get('format') == 'natural-interval-face-flux-v1', 'flux format')
        require(flux['after_hash'] == view['source_hash'] and flux['version'] == view['version'] and flux['end_ns'] == view['tick_ns'] and flux['identity'] == view['identity'], 'flux belongs to another snapshot')
        known = set(out['ids'])
        require(all(f['a'] in known and f['b'] in known for f in flux['faces']), 'flux cells')
        out['flux'] = dict(unit='kg/s', meaning='interval mean net mass flow, a to b positive; not velocity', start_ns=flux['start_ns'], end_ns=flux['end_ns'],
                           faces=[dict(a=f['a'], b=f['b'], value=number(f['mean_net_kg_s'], 2), exact=list(f['mean_net_kg_s'])) for f in flux['faces']])
        out['source']['flux_hash'] = digest(flux)
    return out


def timeline(history, *, audience=AUDIENCE):
    """Stops for the time bar, from history_timeline.Timeline. Committed versions only; no forecast exists yet."""
    require(audience == AUDIENCE, 'player timelines must be filtered by player_access before export')
    stops = history.index()
    require([q['version'] for q in stops] == list(range(len(stops))), 'contiguous versions')
    return dict(format='map-timeline-v1', synthetic=True, audience=AUDIENCE, stops=stops, head=stops[-1]['version'], forecast=None,
                rule='show the last version whose tick is at or before the playhead; never interpolate')


def stop_at(line, tick_ns):
    """Same choice as Timeline.version_at, for checking the page against the engine."""
    require(line.get('format') == 'map-timeline-v1' and type(tick_ns) is int, 'timeline')
    past = [q['version'] for q in line['stops'] if int(q['tick_ns']) <= tick_ns]
    require(past and tick_ns <= int(line['stops'][-1]['tick_ns']), 'tick outside committed history')
    return past[-1]


def compact(f):
    """Short form read by the engine panel of the map page. Display only; keep the full frame as evidence."""
    require(f.get('format') == FORMAT, 'frame format')
    v = {k: q['values'] for k, q in f['fields'].items()}; at = {k: i for i, k in enumerate(f['ids'])}
    return dict(v=f['version'], t=int(f['tick_ns']) / 1e9, sea=f['sea_level_mm'], hash=f['source']['state_hash'][:12], e=v['elevation_mm'], o=''.join('1' if x else '0' for x in v['ocean']),
                d=v['depth_mm'], de=v['elevation_delta_mm'], f=[[at[q['a']], at[q['b']], q['value']] for q in (f['flux'] or dict(faces=[]))['faces'] if q['value']])
