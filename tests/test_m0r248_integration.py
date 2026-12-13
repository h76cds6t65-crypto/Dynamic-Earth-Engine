import tempfile, pathlib, unittest
from tools.experiment_m0r248_integration import fixture, pair, normal
from src import m0_v19 as r
class IntegratedAdmission(unittest.TestCase):
    def test_crash_allocation(self):
        with tempfile.TemporaryDirectory() as d:x=fixture(d)
        self.assertEqual((x['crash_exits'],x['exact_prefixes'],x['retries'],x['inbox_rows'],x['allocated_g'],x['residual_g']),(7,6,3,3,100000000,0))
        self.assertTrue(x['recover_copy_equal'])
    def test_quiescent_pair(self):
        with tempfile.TemporaryDirectory() as d:
            w=r.World(pathlib.Path(d)/'w.db')
            try:
                for i in range(3):
                    normal(w,i);self.assertEqual(pair(w),pair(w,True))
            finally:w.close()
