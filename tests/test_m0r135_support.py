import unittest,copy
from src.spherical_support_candidate import project
from tools.experiment_m0r135_support import B,science

class Support(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()['cases']),105)
    def test_dateline(self):
        v=project(B,(-1000,1000,179500,1000),{});self.assertEqual([r['cell'] for r in v['rows']],[7920,8099,8100,8279]);self.assertIsNone(v['total_ng'])
    def test_partial(self):
        v=project(B,(0,2000,0,1000),{8190:101});r=v['rows'][0];self.assertEqual(r['allocated_ng'],50);self.assertEqual(r['remainder_ng'],51);self.assertEqual(v['total_ng'],50)
    def test_zero_unknown(self):
        v=project(B,(0,2000,0,4000),{8190:0});self.assertEqual(v['known_subtotal_ng'],0);self.assertIsNone(v['total_ng']);self.assertGreater(v['unknown_area_m2'],0)
    def test_invalid(self):
        for b,r,s in ((dict(B,datum='wrong'),(0,1,0,1),{}),(B,(0,0,0,1),{}),(B,(0,1,0,360001),{}),(B,(0,1,0,1),{0:True})):
            with self.assertRaises(ValueError):project(b,r,s)
    def test_immutable(self):
        a=(B,[0,2000,0,2000],{8190:100});old=copy.deepcopy(a);self.assertEqual(project(*a,indexed=False),project(*a,indexed=True));self.assertEqual(a,old)
