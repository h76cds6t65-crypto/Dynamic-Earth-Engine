import unittest
from src.variable_sediment_reference import split,exact,NG
from tools.experiment_m0r26 import spatial,screen

class VariableSediment(unittest.TestCase):
    def test_spatial_screens(self):
        for smooth in (False,True):
            for quadratic in (False,True):
                rows=[spatial(f,smooth,quadratic) for f in (1,2,4,8)]
                self.assertTrue(all(r['residual_ng']==0 for r in rows))
                s=screen(rows)
                self.assertTrue(s['monotone_rmse'] and s['finest_within_10pct'])
                self.assertEqual(s['monotone_export'],smooth or not quadratic)
                if not smooth and quadratic:
                    self.assertLess(rows[1]['signed_relative'],0)
                    self.assertGreater(rows[2]['signed_relative'],0)
    def test_exact_balance(self):
        ref=exact()
        for row in ref:
            self.assertAlmostEqual(sum(row),11,places=12)
            self.assertTrue(min(row)>=0)
        self.assertAlmostEqual(ref[1][2],ref[2][2],places=12)
    def test_convergence(self):
        ref=exact()[-1]; errors=[]
        for d in (4,8,16,32):
            r=split(d); old=split(d,symmetric=False)
            for row in r+old:
                self.assertEqual(sum(row),11*NG);self.assertGreaterEqual(min(row),0)
            self.assertEqual(r[1][2],r[2][2])
            err=[abs(x/NG-y)/y for x,y in zip(r[-1],ref)]
            self.assertTrue(all(e<abs(x/NG-y)/y for e,x,y in zip(err,old[-1],ref)))
            errors.append(err)
        self.assertTrue(all(a>b for row1,row2 in zip(errors,errors[1:]) for a,b in zip(row1,row2)))
        self.assertLessEqual(max(errors[-1]),.01)
    def test_finite_bed(self):
        for bed,s in ((0,0),(0,NG),(1,0),(NG,0)):
            for row in split(32,bed=bed,suspended=s):
                self.assertGreaterEqual(min(row),0);self.assertEqual(sum(row),bed+s)
    def test_domain(self):
        for kw in ({'bed':-1},{'suspended':True},{'symmetric':1},{'cached':1}):
            with self.assertRaises(ValueError):split(4,**kw)
        for d in (True,0,3,64):
            with self.assertRaises(ValueError):split(d)
    def test_cache(self):
        for d in (4,8,16,32):
            for sym in (False,True):
                self.assertEqual(split(d,symmetric=sym),split(d,symmetric=sym,cached=False))
