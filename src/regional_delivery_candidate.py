"""M198: matched exact raster and regional timeline wire output."""
from src.m0 import canonical
from src.natural import need
from src.multi_domain_raster_candidate import rasters as standard
from src.sparse_support_raster import rasters as sparse
from src.raster_wire_candidate import _encode
from src.regional_history_candidate import history


def _derive(pin, raster):
    previous = {}
    frames = []
    for view in raster:
        tick = view['tick']
        need(not frames or tick >= frames[-1]['tick'], 'time reversal')
        pins = tuple((p['identity'],p['seq'],p['version'],p['state_pin'],p['terminal'])
                     for p in view['pins'])
        changes = []
        for z in view['stocks']:
            ident, k = z['domain_identity'], z['id']
            water = z['water_ng']
            visible = None if z['spatial_support'] is None else z['visible']
            old = previous.get((ident,k))
            delta = None if old is None else water-old[0]
            changed = None if old is None or old[1] is None or visible is None else old[1] != visible
            changes.append((ident,k,water,visible,delta,changed))
            previous[ident,k] = water,visible
        frames.append(dict(tick=tick,viewport_nm=tuple(view['rect']),pins=pins,rows=tuple(changes)))
    return dict(layout_pin=pin,scope='COMMITTED_WHOLE_STOCK_DIFFERENCES_NOT_FLUX',
                pin_columns=('identity','seq','version','state_pin','terminal'),
                columns=('identity','id','water_ng','visible','delta_ng','visibility_changed'),
                frames=tuple(frames))


def render(layout, pin, sources, requests, *, mode='standard'):
    """Return two canonical strings. Neither changes a physical commit."""
    need(mode in ('standard','sparse','joined'), 'delivery mode')
    project = standard if mode == 'standard' else sparse
    frames = project(layout,pin,sources,requests)
    if mode == 'joined':
        timeline = _derive(pin,frames)
    else:
        timeline = history(layout,pin,sources,tuple(q[:3] for q in requests),direct=True)
    pixels = canonical(frames) if mode == 'standard' else _encode(frames,owned=True)
    return pixels,canonical(timeline)
