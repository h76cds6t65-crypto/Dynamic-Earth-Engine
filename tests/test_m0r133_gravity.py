import copy,random,unittest
from src.gravity_candidate import field
from src.deep_frame_reference import Stamp,EPOCH
from tools.experiment_m0r133_gravity import science,fixture

class Gravity(unittest.TestCase):
    def setUp(self):self.a=fixture(random.Random(133))
    def test_science(self):self.assertEqual(len(science()['cases']),201)
    def test_duplicate(self):
        f,t,s,d=self.a
        with self.assertRaises(ValueError):field(f,t,s+[s[0]],d)
    def test_domain(self):
        f,t,s,d=self.a
        for bad in (dict(s[0],gm_m3_s2=True),dict(s[0],offset_m=[0,0,0]),dict(s[0],radius_m=1e15)):
            with self.assertRaises(ValueError):field(f,t,[bad],d)
        with self.assertRaises(ValueError):field(f,t,s,[[1e15,0,0]])
        with self.assertRaises(ValueError):field(f,0,s,d)
        with self.assertRaises(ValueError):field(f,t,[dict(id='x',offset_m=[10,0,0],gm_m3_s2=1,radius_m=9)],[[2,0,0]])
    def test_axial_and_zero(self):
        v=field('f',Stamp(EPOCH,0),[dict(id='x',offset_m=[10,0,0],gm_m3_s2=100,radius_m=1)],[[0,0,0],[1,0,0]])
        self.assertEqual(v['anchor_m_s2'],[1,0,0]);self.assertEqual(v['delta_m_s2'][0],[0,0,0]);self.assertAlmostEqual(v['delta_m_s2'][1][0],100/81-1);self.assertAlmostEqual(v['sources'][0]['tensor_s2_inv'][0][0],.2)
    def test_immutable_order(self):
        f,t,s,d=self.a;b=copy.deepcopy(self.a);self.assertEqual(field(*self.a),field(f,t,list(reversed(s)),d,cached=True));self.assertEqual(self.a,b)
