import copy,random,unittest
from src.compound_timeline_candidate import summarize
from tools.experiment_m0r147_compound import B,C,fixture,science

class Compound(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],202)
    def test_missing(self):
        self.assertEqual(summarize(B,0,5,C,[])['joint_ns'],(0,5))
    def test_reject(self):
        a=list(fixture(random.Random(147)));r=a[-1][0]
        for bad in (r[:1]+(('other',*B[1:]),)+r[2:],r[:2]+('kg',)+r[3:],r[:4]+(r[3],)+r[5:]):
            with self.assertRaises(ValueError):summarize(*a[:-1],[bad])
        with self.assertRaises(ValueError):summarize(*a[:-1],[r,r])
    def test_immutable(self):
        a=fixture(random.Random(147));b=copy.deepcopy(a);self.assertEqual(summarize(*a),summarize(*a,indexed=False));self.assertEqual(a,b)
