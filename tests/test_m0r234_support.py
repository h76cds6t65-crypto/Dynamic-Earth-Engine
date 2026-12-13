import unittest
from src.support_rollup_candidate import initial,edit
from tools.experiment_m0r234_support import science

class SupportRollup(unittest.TestCase):
    def test_oracle(self):
        r=science();self.assertEqual(r['oracle_checks'],432);self.assertEqual(r['rejections'],14)
    def test_unknown_zero(self):
        h=initial((((0,0),(None,)*25),((0,35),(0,)*25)))
        self.assertIsNone(h.rows[0][3][3]);self.assertEqual(h.rows[1][3][3],0)
        self.assertEqual(h.rows[0][3][0],0);self.assertEqual(h.rows[1][3][1],0)
    def test_same_mean(self):
        h=initial((((8,0),(1,-1)+(0,)*23),))
        g=edit(h,0,(((8,0),0,-1),((8,0),1,1)),incremental=True)
        self.assertEqual(h.rows[0][3],g.rows[0][3]);self.assertEqual(g.rows[0][1],1)
    def test_invalid(self):
        for key,v in (((18,0),0),((0,36),0),((False,0),0),((0,0),True)):
            with self.assertRaises(ValueError):initial(((key,(v,)*25),))
