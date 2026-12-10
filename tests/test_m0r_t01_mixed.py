import unittest
from src.mixed_mesh_candidate import cells,audit,edge_index
from tools.experiment_m0r87_mixed import cases,reference,compare_geo

class Mixed(unittest.TestCase):
    def test_all_masks(self):
        for name,r,c,s,m in cases():
            with self.subTest(name=name):
                self.assertEqual(audit(r,c,s,m)['cells'],r*c+3*len(m))
    def test_reference(self):
        for name,r,c,s,m in cases():
            p=cells(r,c,s,m);self.assertEqual(edge_index(p),reference(p)[0])
    def test_geo(self):
        self.assertEqual(compare_geo(2,2,501),16)
        self.assertEqual(compare_geo(10,10,500),400)
    def test_stable_ids_and_exclusivity(self):
        mask={(0,0)}; base=cells(2,2,501,set()); mixed=cells(2,2,501,mask)
        self.assertEqual(mask,{(0,0)})
        self.assertNotIn('r0c0',mixed)
        for k in set(base)-{'r0c0'}: self.assertEqual(base[k],mixed[k])
        self.assertEqual(set(mixed)-set(base),{f'r0c0/t{i}' for i in range(4)})
    def test_invalid(self):
        for r,c,s,m in [(0,2,1,set()),(2,2,0,set()),(2,2,1,{(2,0)}),(2,2,1,{(True,0)}),(2,2,1,[(0,0)]),(True,2,1,set())]:
            with self.assertRaises(ValueError): cells(r,c,s,m)
    def test_odd_rectangular_single(self):
        self.assertEqual(audit(1,3,3,{(0,1)})['mixed'],2)
