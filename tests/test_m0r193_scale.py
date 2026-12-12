import tempfile
import unittest
from tools.experiment_m0r193_scale import (canonical, group, setup, one, many, single_json,
                                         multi_json, science, _encode)


class Scale(unittest.TestCase):
    def test_size_and_caps(self):
        r = science()
        self.assertEqual((len(r['cases']), r['rejected'], r['limit_views']), (12,7,64))

    def test_mixed_sizes_including_missing(self):
        with tempfile.TemporaryDirectory() as root:
            data = [setup(root,i) for i in range(2)]
            for n, fn, ref in ((1, single_json, one), (2, multi_json, many)):
                _, p = group(data[:n], 12)
                r = tuple((*z[:-2], j+1, 63-j) for j,z in enumerate(p[-1]))
                if n == 1:
                    r += ((42, [1, 1, 1, 1], 1, 1),)
                self.assertEqual(fn(*p[:-1], r, intern=True), canonical(ref(*p[:-1], r)))

    def test_cache_bound_and_escaped_metadata(self):
        v = [{'land_overlap_numerators':[[k,10**30] for k in range(700)],
              'unknown_numerators':[[701,0],[701,0]], 'name':'測試\n"\\'}]
        self.assertEqual(_encode(v), canonical(v))
