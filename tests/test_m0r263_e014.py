import unittest
from src import e014_seam_vector as v
from tools.experiment_m0r263_e014 import cases, science

class E014(unittest.TestCase):
    def test_science(self):
        s=science(); self.assertEqual(s['edges'],732); self.assertEqual(s['corners'],48)
    def test_same_face(self):
        self.assertEqual(v.convert(0,0,(1,0,0),(3,-4)),(3.,-4.))
    def test_corner_count(self):
        for n in (1,2,7):
            e,p,c=cases(n); self.assertEqual(len(p),72*n); self.assertEqual(len(c),8)
