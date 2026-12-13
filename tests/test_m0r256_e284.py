import unittest,tempfile
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from src import m0_v19 as n
from src.e284_native_frame import bind,verify,compile_route
from src.spacetime import Z
from tools.experiment_m0r256_e284 import run

class NativeFrame(unittest.TestCase):
    def test_integrated_fixture(self):
        with tempfile.TemporaryDirectory() as td:
            r=run(Path(td));self.assertEqual((r['checks'],r['rejections'],r['commits']),(756,28,4))
    def test_head_change_during_projection(self):
        with tempfile.TemporaryDirectory() as td, closing(n.World(Path(td)/'world.db')) as w:
            original=w.project
            def changed(*args):
                r=original(*args);w.execute('coordinator',n.command('step',0,'step',to=10**6),1);return r
            with patch.object(w,'project',side_effect=changed),self.assertRaisesRegex(ValueError,'head changed'):
                bind(w)
            self.assertEqual(w.snapshot()['version'],1)
            self.assertEqual(bind(w).version,1)
    def test_affine_invalid(self):
        with tempfile.TemporaryDirectory() as td, closing(n.World(Path(td)/'world.db')) as w:
            b=bind(w);a=compile_route(b.graph,'desk','root',b.stamp)
            with self.assertRaises(ValueError):a.apply((.01,0,0),Z,b.stamp)
            with self.assertRaises(ValueError):a.apply(Z,Z,b.stamp.advance(1))
