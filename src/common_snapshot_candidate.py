"""M154-A: source-isolated native receipt views, never physical authority."""
from dataclasses import dataclass
from hashlib import sha256
import json
from math import isfinite


def packed(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def pin(x):
    return sha256(packed(x)).hexdigest()


@dataclass(frozen=True)
class View:
    source: str
    artifact: str
    case: int
    window: int
    state_pin: str
    receipt_pin: str
    support: bytes
    version: int
    start_ns: int
    end_ns: int
    fields: tuple
    status: str = "NATIVE_ONLY"

    @property
    def key(self):
        return self.source, self.artifact, self.case, self.window


def project(source, raw, expected):
    if source not in ('M150', 'M151', 'M153'):
        raise ValueError('unsupported source')
    if sha256(raw).hexdigest() != expected:
        raise ValueError('artifact hash')
    data = json.loads(raw)
    out = []
    for i, row in enumerate(data['rows']):
        for j, r in enumerate(row if source == 'M150' else [row]):
            if source == 'M150':
                a, b, f, q = (r[k] for k in ('start', 'end', 'forcing', 'receipt'))
                t, e = a['tick_s'] * 10**9, b['tick_s'] * 10**9
                support = b['support']
                if f['support'] != support or f['version'] != a['version'] or (f['start_s'], f['end_s']) != (a['tick_s'], b['tick_s']):
                    raise ValueError('forcing binding')
                fields = [('surface.temperature', 'K', 'endpoint', b['temperature_k']),
                          ('surface.absorbed', 'J/m2', 'interval', q['surface_j_m2']),
                          ('surface.heat_change', 'J/m2', 'interval', q['thermal']['stored_change_j_m2']),
                          ('atmosphere.absorbed', 'J/m2', 'interval', q['atmosphere_j_m2']),
                          ('space.escaped', 'J/m2', 'interval', q['escaped_j_m2'])]
            elif source in ('M151', 'M153'):
                a, f = r['inputs']; q = r['result']; b = q['state']
                t, e = a['tick'], b['tick']; support = b['support']
                if f['support'] != support or f['version'] != a['version'] or (f['start'], f['end']) != (t, e):
                    raise ValueError('forcing binding')
                if f['state_pin' if source == 'M151' else 'pin'] != pin(a):
                    # Precisely pinned historical defect; never use its values as a valid view.
                    if (source, expected, i, j) != ('M153', '43af6cffd7748a33a0b229442ea3698c7eeb807faa059e59d3d7cdc26e69221d', 204, 0):
                        raise ValueError('start state pin')
                    out.append(View(source, expected, i, j, pin(b), pin(q), packed(support), b['version'], t, e, (), 'QUARANTINED_START_PIN'))
                    continue
                if source == 'M151':
                    fields = [('air.vapor', 'ng', 'stock', b['parcel'][0]),
                              ('air.cloud', 'ng', 'stock', b['parcel'][1]),
                              ('surface.water', 'ng', 'stock', b['surface'][0]),
                              ('surface.sensible', 'J', 'stock', b['surface'][1]),
                              ('air.temperature', 'K', 'endpoint', b['parcel'][3]),
                              ('rain', 'ng', 'interval', q['rain_ng']),
                              ('evaporation', 'ng', 'interval', q['evap_ng'])]
                else:
                    if set(b['stocks']) != {'A', 'B', 'pumped', 'soil', 'surface'}:
                        raise ValueError('stock schema')
                    fields = [(k, 'ng', 'boundary-account' if k == 'pumped' else 'stock', b['stocks'][k]) for k in sorted(b['stocks'])]
                    fields += [('infiltration.cumulative', 'ng', 'diagnostic', b['cumulative']),
                               ('soil.capacity', 'ng', 'diagnostic', q['soil_capacity_ng'])]
            else:
                raise ValueError('unsupported source')
            if a['support'] != support or type(b['version']) is not int or b['version'] != a['version'] + 1 or not (type(t) is type(e) is int and 0 <= t < e):
                raise ValueError('state binding')
            if any(type(v) not in (int, float) or not isfinite(v) for _, _, _, v in fields):
                raise ValueError('field value')
            out.append(View(source, expected, i, j, pin(b), pin(q), packed(support), b['version'], t, e, tuple(fields)))
    return tuple(out)


def query(views, keys, *, indexed=False):
    """Return source-native views or None; no implicit spatial join or sum."""
    ids = [v.key for v in views]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate view')
    idx = dict(zip(ids, views)) if indexed else None
    return tuple(idx.get(k) if indexed else next((v for v in views if v.key == k), None) for k in keys)
