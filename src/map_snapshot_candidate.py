"""M154-B: immutable, pinned local display, never cross-source physical authority."""
from dataclasses import dataclass
from hashlib import sha256
import json
from html import escape
from src.m0 import digest
from src.subsurface_view_candidate import aggregate, binding, FIELDS, SURFACE
from src.evolution_view_candidate import seek

PINS = {
    '114': 'b3eed314319144fcf9c3f4786008cdf048ab00a7790d597ff72a7cee96e86fbf',
    '125': 'dd9a7f4a8daf9b4b1e21f68ce66c7c5a5202ad6bf3c385650ad175f05e359467',
    '135': '25969c19b6305717a9fe0bd008488d43fe964b5651152cb015f19b3bb85b0fbe',
    '141': 'e14680de4507c55bc593770a6f116ff90a7b8b41ccaa24c73659de9c5b8ae5c9',
    '154A': 'caafe24a61c7a5fb0ea011391eea9be3f5cee27c0367f80c339bedc4a61f78ea',
}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def load(source, raw):
    need(type(raw) is bytes and sha256(raw).hexdigest() == PINS[source], 'artifact pin')
    return json.loads(raw)


def matched(frame, frame_pin, historical):
    """Only M125's identical M114 frame projection; never an additional stock."""
    need(digest(frame) == frame_pin, 'frame pin')
    b = binding(frame)
    need(historical['version'] == b['version'] and historical['stream'] == b['identity']['profile'], 'history identity')
    result = historical['result']
    need(historical['factor'] == result['factor'] and result['factor'] in (1, 2, 5), 'LOD factor')
    need(result['binding'] == b and result['frame_sha256'] == frame_pin and result['evidence_sha256'] is None, 'support/state mismatch')
    need(result == aggregate(frame, frame_pin, result['factor']), 'projection mismatch')
    return result


@dataclass(frozen=True)
class Prepared:
    """Canonical immutable display bytes; construct via prepare; trusted local only."""
    payload: bytes


def prepare(history, projections, stream, version, factor):
    need(stream in ('natural', 'civil') and type(version) is int and type(factor) is int, 'selection')
    h = history['streams'][stream]
    matches = [i for i,f in enumerate(h['frames']) if f['map']['version'] == version]
    need(len(matches) == 1, 'missing/duplicate frame')
    i = matches[0]; frame = h['frames'][i]; pin = h['hashes'][i]
    need(seek(h['delta'], i, h['hashes']) == frame and digest(frame) == pin, 'delta or frame pin')
    candidates = [r for r in projections['historical'] if (r['stream'],r['version'],r['factor']) == (stream,version,factor)]
    need(len(candidates) == 1, 'missing/duplicate projection')
    r = matched(frame, pin, candidates[0]); b = r['binding']
    return Prepared(encode({'binding': b, 'frame_pin': pin, 'factor': factor,
        'provenance': {'M114': PINS['114'], 'M125': PINS['125']},
        'blocks': r['blocks'], 'scope': 'ONE_SOURCE_STOCK_ALIAS_DISPLAY_ONLY'}))


def viewport(prepared, camera):
    """Camera (row, col, height, width) is a cell-aligned clip, not physics AMR."""
    p = json.loads(prepared.payload); g = p['binding']['grid']
    need(type(camera) is tuple and len(camera) == 4 and all(type(i) is int for i in camera), 'camera')
    y,x,h,w = camera
    need(0 <= y < g['rows'] and 0 <= x < g['cols'] and h > 0 and w > 0 and y+h <= g['rows'] and x+w <= g['cols'], 'camera bounds')
    visible = []
    for b in p['blocks']:
        by,bx = b['origin_rc']; bh,bw = b['shape_rc']
        if by < y+h and y < by+bh and bx < x+w and x < bx+bw:
            visible.append(b)
    # Whole intersecting block values are preserved. No fractional crop stock or visible total.
    return {k:v for k,v in p.items() if k != 'blocks'} | {'camera_rc': list(camera), 'blocks': visible, 'value_support': 'WHOLE_BLOCK_NOT_CLIPPED_STOCK'}


def svg(view):
    """Actual static 2D diagnostic viewport; water stock bins and missing underground band."""
    y,x,h,w = view['camera_rc']; b = view['binding']; side = b['grid']['side_mm']
    caption = escape(f"{b['identity']['world']} v{b['version']} t={b['tick_ns']} ns; cell={side} mm; LOD={view['factor']}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="440" viewBox="0 0 400 440">',
           '<rect width="400" height="440" fill="white"/>', f'<text x="8" y="18" font-size="9">{caption}</text>',
           f'<svg x="0" y="30" width="400" height="380" viewBox="{x} {y} {w} {h}" overflow="hidden" preserveAspectRatio="xMidYMid meet">']
    for r in view['blocks']:
        by,bx = r['origin_rc']; bh,bw = r['shape_rc']; water = r['surface']['water_ng']
        # Mean stock per cell only for colour; use native exact integer division.
        fill = '#d7e5c9' if water == 0 else '#78a9d1' if water//len(r['cells']) < 10**14 else '#245b89'
        out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{fill}" stroke="#fff" stroke-width=".035"/>')
    out += ['</svg>','<text x="8" y="424" font-size="10">Water ng/cell: zero / below 1e14 / at least 1e14</text>',
            '<text x="8" y="437" font-size="10">Underground unknown; no spatial binding to other sources</text>','</svg>']
    return '\n'.join(out)+'\n'


def detached(sphere, coverage, native):
    """Catalogue only, no map coordinates fabricated for unbound sources."""
    need(all(r['support'] is None for r in coverage['rows']), 'unexpected coverage support')
    need(native['physical_bindings'] == 0, 'unexpected native binding')
    return {'M135': {'artifact': PINS['135'], 'status': 'INDEPENDENT_NOMINAL_SPHERE', 'cases': len(sphere['cases'])},
            'M141': {'artifact': PINS['141'], 'status': 'UNKNOWN_PHYSICAL_SUPPORT', 'fields': len(coverage['rows'])},
            'M154A': {'artifact': PINS['154A'], 'status': 'SOURCE_NATIVE_ONLY', 'views': len(native['views']), 'quarantined': len(native['quarantined'])},
            'physical_bindings': 0, 'cross_source_totals': None}
