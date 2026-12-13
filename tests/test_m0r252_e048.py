import tempfile,unittest
from src import e048_delay_candidate as e,m0_v19 as r
from src.m0 import Rejected
from tools.experiment_m0r252_e048 import fixture,STRATEGIES
class Delay(unittest.TestCase):
    def test_integrated(self):
        with tempfile.TemporaryDirectory() as d: result=fixture(d)
        self.assertEqual(result['commits'],18);self.assertEqual(result['late_rollbacks'],18)
    def test_plan_pin(self):
        state=r.genesis();self.assertEqual(e.prepare('k',state,STRATEGIES[0]),e.prepare('k',state,dict(reversed(list(STRATEGIES[0].items())))))
        self.assertNotEqual(e.prepare('k',state,STRATEGIES[0]),e.prepare('k',state,STRATEGIES[1]))
    def test_no_strategy(self):
        with self.assertRaises(Rejected): e.prepare('k',r.genesis(),{'water':'same-step','grain':'same-step'})
