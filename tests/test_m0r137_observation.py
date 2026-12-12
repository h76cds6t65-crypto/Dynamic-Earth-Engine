import copy,random,unittest
from src.m0 import digest
from src.observation_view_candidate import report
from tools.experiment_m0r137_observation import science,fixture

class Observation(unittest.TestCase):
    def setUp(self):self.a=fixture(random.Random(137))
    def run_report(self):return report(self.a,digest(self.a))
    def test_science(self):self.assertEqual(len(science()['cases']),201)
    def test_holdout_frozen(self):
        a=self.run_report()
        self.a['records'][-1]['value']=999999
        b=self.run_report()
        self.assertEqual((a['bias'],a['fit_pin']),(b['bias'],b['fit_pin']))
    def test_missing_calibration(self):
        for r in self.a['records']:
            if r['split']=='calibration':r.update(value=None,reason='absent')
        a=self.run_report();self.assertIsNone(a['bias']);self.assertEqual(a['corrected']['n'],0);self.assertGreater(a['raw']['n'],0)
    def test_zero(self):
        r=self.a['records'][0];r.update(value=0,prediction=0,reason=None)
        a=self.run_report();self.assertEqual(a['rows'][0]['raw'],[0,1])
    def test_rejections(self):
        for patch in [dict(group='C'),dict(cell='0'),dict(bound=-1),dict(license='unknown'),dict(end=0)]:
            a=copy.deepcopy(self.a);a['records'][-1].update(patch)
            with self.assertRaises(ValueError):report(a,digest(a))
        with self.assertRaises(ValueError):report(self.a,'wrong')
    def test_immutable(self):
        a=copy.deepcopy(self.a);self.assertEqual(report(a,digest(a),indexed=False),report(a,digest(a),indexed=True));self.assertEqual(a,self.a)
