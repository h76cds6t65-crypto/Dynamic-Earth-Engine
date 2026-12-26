import copy, tempfile, unittest
from pathlib import Path
from fractions import Fraction
from src import m0_v19 as rt, map_frame_export_candidate as x, micro_world_map as m
from src.m0 import digest, Rejected
from tools.export_map_frames import frames
from tools.experiment_m0r37_timeline import fixture


class MapFrameExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frames = frames()

    def view(self, **kw):
        s = rt.genesis('natural'); return s, m.project(s, rt.identity('natural'), digest(s), **kw)

    def test_values_match_source_and_authority_is_untouched(self):
        s, v = self.view(); h, hv = digest(s), digest(v); f = x.frame(v); n = s['natural']
        for i, k in enumerate(f['ids']):
            self.assertEqual(f['fields']['elevation_mm']['values'][i], n['elevation_mm'][k])
            self.assertEqual(f['fields']['bed_solid_ng']['values'][i], str(n['bed_solid_ng'][k]))
            a, b = f['fields']['depth_mm']['exact'][i]
            self.assertEqual(int(a), n['water_ng'][k]); self.assertAlmostEqual(f['fields']['depth_mm']['values'][i], float(Fraction(int(a), int(b))), delta=.005)
        f['ids'][0] = 'x'; f['fields']['elevation_mm']['values'][0] = 9; f['identity']['schema'] = 1
        self.assertEqual((digest(s), digest(v)), (h, hv))

    def test_missing_stays_missing(self):
        s, v = self.view(); f = x.frame(v)
        self.assertTrue(all(q is None for q in f['fields']['elevation_delta_mm']['values']))
        for i, k in enumerate(f['ids']):
            self.assertEqual(f['fields']['concentration_kg_m3']['values'][i] is None, s['natural']['water_ng'][k] == 0)
        self.assertIsNone(f['flux']); self.assertIn('instantaneous_flow', f['unavailable'])

    def test_wrong_flux_or_audience_is_rejected(self):
        s, v = self.view()
        with self.assertRaises(Rejected): x.frame(v, audience='player')
        with self.assertRaises(Rejected): x.frame(v, flux=dict(format='natural-interval-face-flux-v1', after_hash='0' * 64, version=0, end_ns='0', identity=v['identity'], faces=[]))
        q = copy.deepcopy(v); q['cells'].reverse()
        with self.assertRaises(Rejected): x.frame(q)

    def test_real_sequence(self):
        f = self.frames
        self.assertEqual(len(f), 15); self.assertEqual([q['version'] for q in f], list(range(15)))
        self.assertEqual(sum(q['flux'] is not None for q in f), 12)
        self.assertTrue(all(q['ledger']['water_residual_ng'] == q['ledger']['solid_residual_ng'] == '0' for q in f))
        self.assertEqual([digest(q) for q in frames()], [digest(q) for q in f])

    def test_compact_keeps_the_same_numbers(self):
        for q in self.frames:
            c = x.compact(q)
            self.assertEqual(c['e'], q['fields']['elevation_mm']['values']); self.assertEqual(c['d'], q['fields']['depth_mm']['values'])
            self.assertEqual(len(c['o']), 100); self.assertTrue(all(0 <= a < 100 and 0 <= b < 100 for a, b, _ in c['f']))


    def test_time_bar_matches_committed_history(self):
        with tempfile.TemporaryDirectory() as d:
            t, views, _ = fixture(Path(d) / 'a.db')
        line = x.timeline(t)
        self.assertEqual((len(line['stops']), line['head'], line['forecast']), (15, 14, None))
        for q, v in zip(line['stops'], views):
            self.assertEqual(q['state_hash'], x.frame(v)['source']['state_hash'])
        for tick in [0, 1, 249999999, 250000000, 999999999, 1000000000, 3000000000]:
            self.assertEqual(x.stop_at(line, tick), t.version_at(tick))
        for bad in (-1, 3000000001):
            with self.assertRaises(Rejected): x.stop_at(line, bad)
        with self.assertRaises(Rejected): x.timeline(t, audience='player')


if __name__ == '__main__': unittest.main()
