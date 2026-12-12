import json
import unittest
from hashlib import sha256
from pathlib import Path
from src.common_snapshot_candidate import project, query, pin

NAMES = {'M150':'radthermal', 'M151':'moisture-interface', 'M153':'soil-aquifer'}


def load(source):
    p = Path('evidence') / (source.replace('M','M0R',1)+'-'+NAMES[source]+'.json')
    raw = p.read_bytes()
    return raw, sha256(raw).hexdigest()


class Snapshot(unittest.TestCase):
    def test_native_extraction(self):
        for source in NAMES:
            raw, h = load(source); views = project(source, raw, h)
            rows = json.loads(raw)['rows']
            native = [r for chain in rows for r in chain] if source == 'M150' else [r['result'] for r in rows]
            self.assertEqual(len(views), len(native))
            for v, r in zip(views, native):
                b = r['end'] if source == 'M150' else r['state']
                self.assertEqual(v.state_pin, pin(b))
                if v.status != 'NATIVE_ONLY':
                    self.assertEqual((source, v.case, v.status, v.fields), ('M153', 204, 'QUARANTINED_START_PIN', ()))
                    continue
                values = {k: x for k, _, _, x in v.fields}
                if source == 'M150':
                    self.assertEqual(values['surface.temperature'], b['temperature_k'])
                    self.assertEqual(values['surface.absorbed'], r['receipt']['surface_j_m2'])
                    self.assertEqual(values['surface.heat_change'], r['receipt']['thermal']['stored_change_j_m2'])
                    self.assertEqual(values['space.escaped'], r['receipt']['escaped_j_m2'])
                    self.assertEqual(values['atmosphere.absorbed'], r['receipt']['atmosphere_j_m2'])
                elif source == 'M151':
                    self.assertEqual([values[k] for k in ('air.vapor','air.cloud','surface.water','surface.sensible','air.temperature','rain','evaporation')], [*b['parcel'][:2], *b['surface'], b['parcel'][3], r['rain_ng'], r['evap_ng']])
                else:
                    self.assertEqual({k: values[k] for k in b['stocks']}, b['stocks'])
                    self.assertEqual(values['infiltration.cumulative'], b['cumulative'])
                    self.assertEqual(values['soil.capacity'], r['soil_capacity_ng'])
                    self.assertEqual(next(f[2] for f in v.fields if f[0]=='pumped'), 'boundary-account')
                    self.assertEqual(next(f[2] for f in v.fields if f[0]=='infiltration.cumulative'), 'diagnostic')

    def test_camera_and_missing(self):
        views = tuple(v for source in NAMES for v in project(source, *load(source)))
        a = views[0].key; b = views[-1].key; missing = ('M151', views[0].artifact, 0, 0)
        original = repr(views)
        self.assertEqual(query(views,[a,missing,b]), query(views,[a,missing,b],indexed=True))
        self.assertIsNone(query(views,[missing])[0])
        self.assertEqual(query(views,[b,a]), (views[-1],views[0]))
        self.assertEqual(repr(views), original)
        with self.assertRaises(ValueError): query(views+(views[0],),[a])

    def test_bad_binding(self):
        raw, h = load('M150')
        with self.assertRaises(ValueError): project('M150',raw+b' ',h)
        d = json.loads(raw); d['rows'] = d['rows'][:1]; d['rows'][0][0]['forcing']['version'] += 1
        changed = json.dumps(d).encode()
        with self.assertRaises(ValueError): project('M150',changed,sha256(changed).hexdigest())
        raw, _ = load('M151'); d=json.loads(raw); d['rows']=d['rows'][:1]
        d['rows'][0]['inputs'][1]['state_pin']='0'*64; changed=json.dumps(d).encode()
        with self.assertRaises(ValueError): project('M151',changed,sha256(changed).hexdigest())
