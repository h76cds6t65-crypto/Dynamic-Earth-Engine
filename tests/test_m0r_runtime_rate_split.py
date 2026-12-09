import unittest
from src.runtime_rate_split_reference import run, exact, step, NG, NS

class RuntimeRateSplitTest(unittest.TestCase):
    def test_analytic_balance(self):
        for b,s,x,w in exact():
            self.assertAlmostEqual(b+s+x,1001.,places=10)
        self.assertEqual(exact()[-1][-1],825.)

    def test_independent_screen(self):
        ref=exact()[-1]; prev=[float('inf')]*2
        for d in (4,8,16,32):
            candidate=run(d)[-1]; baseline=run(d,candidate=False)[-1]
            for j,i in enumerate((1,2)):
                e=abs(candidate[i]/NG-ref[i])/ref[i]
                self.assertLess(e,prev[j]); prev[j]=e
                self.assertLess(e,abs(baseline[i]/NG-ref[i])/ref[i])
        self.assertLessEqual(max(prev),.01)

    def test_integer_stage_balance(self):
        for d in (4,8,16,32):
            for candidate in (True,False):
                for row,w in zip(run(d,candidate=candidate),(950,950,850,825)):
                    self.assertEqual(sum(row[:3]),1001*NG)
                    self.assertEqual(row[3],w*NG)
                    self.assertGreaterEqual(min(row),0)

    def test_small_bed(self):
        for bed in (0,1,NG):
            for row in run(32,bed=bed):
                self.assertEqual(sum(row[:3]),bed+NG)
                self.assertGreaterEqual(min(row),0)

    def test_no_outflow(self):
        b,s,x=step(0,NG,1000*NG,0,NS//4)
        self.assertEqual(x,0);self.assertGreater(b,0);self.assertEqual(b+s,NG)

    def test_invalid(self):
        for args in ((1,1,0,0,1),(1,1,1,1,1),(1,1,5,-1,1),(1,1,5,0,0),(True,1,5,0,1)):
            with self.assertRaises(ValueError): step(*args)
        with self.assertRaises(ValueError): run(3)

    def test_cache_and_repeat(self):
        for d in (4,8,16,32):
            self.assertEqual(run(d),run(d,cached=False))
            self.assertEqual(run(d),run(d))
