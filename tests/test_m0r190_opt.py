import random
import tempfile
import unittest
from unittest.mock import patch
from src.m0 import Rejected
from src.sparse_support_raster import _runs, single, rasters
from src.streaming_history_candidate import StreamingWorld
from tools.experiment_m0r190_opt import fixture, workload, args, fresh, science, one, many


class Sparse(unittest.TestCase):
    def test_fraction_and_rejections(self):
        self.assertEqual(science()['rejected'], 10)

    def test_axis(self):
        rng = random.Random(190)
        for _ in range(4000):
            x, a = (rng.randrange(-100, 100) for _ in range(2))
            w, n, u = (rng.randint(1, 64) for _ in range(3))
            spans = [0]*n
            for i, j, v in _runs(x, w, n, a, u):
                self.assertTrue(0 <= i < j <= n and 0 < v <= w and not any(spans[i:j]))
                spans[i:j] = [v]*(j-i)
            ref = [max(0, min(x*n+(i+1)*w, (a+u)*n)-max(x*n+i*w, a*n)) for i in range(n)]
            self.assertEqual(spans, ref)

    def test_no_alias_or_stale_time(self):
        with tempfile.TemporaryDirectory() as root:
            data, mem, s, l = fixture(root)
            r = workload(data, mem, 'timeline')[0]
            a, b = rasters(l, l.pin, s, (r, r))
            a['unknown_numerators'][0][0] = -1
            a['layers'][0]['land_overlap_numerators'][0][0] = -1
            a['layers'][0]['anchor_pixels']['land/A'][0] = -1
            a['layers'][0]['boundary_segments'][0]['segment_nm'][0][0] = -1
            self.assertEqual([b], many(l, l.pin, s, (r,)))
            with self.assertRaises(Rejected):
                rasters(l, l.pin, s, (r, (r[0]+1, *r[1:])))

    def test_single_detached(self):
        with tempfile.TemporaryDirectory() as root:
            d = fixture(root)[0][0]
            r = (1, d[2]['rect'], 64, 64)
            a, b, missing = single(*args(d), (r, r, (99, *r[1:])))
            a['domain'][0] = a['rect'][0] = a['interval_evidence'][0]['stage'] = -1
            a['land_overlap_numerators'][0][0] = -1
            self.assertIsNone(missing)
            self.assertEqual([b], one(*args(d), (r,)))

    def test_full_replay(self):
        with tempfile.TemporaryDirectory() as root:
            data, mem, s, l = fixture(root)
            r = workload(data, mem, 'timeline')
            orig, seen = StreamingWorld._advance, []
            def track(w, *aa, **kw):
                seen.append((w.identity, aa[1]))
                return orig(w, *aa, **kw)
            with patch.object(StreamingWorld, '_advance', track):
                self.assertEqual(rasters(l, l.pin, fresh(data, 1), r), rasters(l, l.pin, s, r))
            self.assertEqual(seen, [(d[6], q) for d in data for q in range(2)])
