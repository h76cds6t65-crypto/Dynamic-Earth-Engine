import unittest,copy
from tools.experiment_m0r261_transport import capture,replay,groups,pulses,reference_pulse,KG,EXPECTED
class FrozenTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.frames,cls.result=capture(2)
    def test_exact_replay(self):
        result=replay(self.frames);self.assertEqual(result['export_ng']/KG,EXPECTED[2]);self.assertEqual(result['cell_steps'],1600)
    def test_corrupt_replay(self):
        bad=copy.deepcopy(self.frames[:1]);bad[0]['rec_export']+=1
        with self.assertRaises(AssertionError):replay(bad)
    def test_pulse_reference_and_optimization(self):
        sources=('r1c1','r1c2','r4c4');a=pulses(self.frames,2,sources);self.assertEqual(a,pulses(self.frames,2,sources,compiled=False))
        for p in sources:
            ref=reference_pulse(self.frames,2,p);self.assertTrue(all(a[p][k]==v for k,v in ref.items()));self.assertEqual(a[p]['export_ng']+a[p]['suspended_ng']+a[p]['dry_ng'],KG)
