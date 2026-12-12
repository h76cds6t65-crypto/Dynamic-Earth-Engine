"""M191: material coordinates on M135's nominal sphere. No target-cell remap."""
from math import radians, cos, sin
from src.deep_frame_reference import Stamp, EPOCH
from src.m0 import digest
from src.plate_rotation_candidate import step, unit
from src.spherical_support_candidate import D, NC, project, need

SCOPE = 'PRESCRIBED_RIGID_IMAGE_OF_SOURCE_SUPPORT_ONLY'


def source_pin(binding, rectangle, stocks):
    return digest(['m191-source-v1', binding, rectangle, sorted(stocks.items())])


def _parts(rect, cell):
    south, north, west, width = rect
    r, c = divmod(cell, NC)
    y, x = r*D-90000, c*D-180000
    for shift in (0, 360000):
        lo = max(west-shift, x)
        hi = min(west+width-shift, x+D)
        if lo < hi:
            yield max(y, south), min(y+D, north), lo, hi


def _samples(bounds):
    # Half-millidegree integer coordinates; identify seam and polar vertices.
    s, n, w, e = bounds
    for lat in (2*s, s+n, 2*n):
        for lon in (2*w, w+e, 2*e):
            yield lat, 0 if abs(lat) == 180000 else (lon+360000) % 720000 - 360000


def _xyz(key):
    lat, lon = key
    if abs(lat) == 180000:
        return (0., 0., 1. if lat > 0 else -1.)
    a, b = radians(lat/2000), radians(lon/2000)
    return cos(a)*cos(b), cos(a)*sin(b), sin(a)


def image(binding, rectangle, stocks, expected_pin, enabled, axis, rate, start, end, *, shared=False):
    """Full curved extent = rotation of the parametrized source intervals.

    Samples are in south-to-north, west-to-east order, not polygon chords.
    Inventory is attached to the source once, including for a split footprint.
    """
    need(type(start) is Stamp and type(end) is Stamp and start.epoch == EPOCH, 'clock')
    source = project(binding, rectangle, stocks)
    need(start.ns == binding['tick_ns'], 'source time')
    need(expected_pin == source_pin(binding, rectangle, stocks), 'source pin')
    need(len(source['rows'])*9 <= 4096, 'support budget')
    parts = tuple((row['cell'], box) for row in source['rows'] for box in _parts(rectangle, row['cell']))
    need(len(parts)*9 <= 4096, 'fragment budget')
    keys = [k for _, box in parts for k in _samples(box)]
    unique = dict.fromkeys(keys) if shared else keys
    rotation = step(binding['frame'], enabled, axis, rate, start, end, tuple(map(_xyz, unique)))
    coords = [p for p, _ in rotation['rows']]
    if shared:
        table = dict(zip(unique, coords))
        coords = [table[k] for k in keys]
    fragments = tuple((cell, bounds, tuple(coords[9*i:9*i+9]))
                      for i, (cell, bounds) in enumerate(parts))
    return dict(scope=SCOPE, source=source, source_pin=expected_pin, epoch=start.epoch,
                axis=axis, rate_rad_s=rate, start_ns=start.ns, end_ns=end.ns,
                fragments=fragments)


def front_samples(view, eye):
    """Indices only, with the limb included. Not an occlusion or coverage test."""
    a, b, c = unit(eye)
    return tuple((i, j) for i, (_, _, points) in enumerate(view['fragments'])
                 for j, (x, y, z) in enumerate(points) if a*x+b*y+c*z >= 0)
