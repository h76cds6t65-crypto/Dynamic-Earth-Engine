import unittest,random
from src.mixed_quantum_feedback_candidate import integer_proposals,fraction_proposals,cancel
from tools.experiment_m0r100_feedback import run
class Feedback(unittest.TestCase):
    def test_micro(self):
        debt={0:0};total=0
        for _ in range(10000):
            x,debt=integer_proposals(100,{0:370},debt,1000);total+=x[0]
        self.assertEqual((total,debt[0]),(3700,0))
    def test_ties(self):
        a=run('faces_tie',integer_proposals,1000);self.assertEqual(a['transfers'],[500,500])
    def test_reference(self):
        rng=random.Random(100)
        for _ in range(1000):
            d={k:rng.randrange(1000) for k in range(5)};r={k:rng.randrange(1000) for k in d}
            self.assertEqual(integer_proposals(10,d,r,1000),fraction_proposals(10,d,r,1000))
            self.assertEqual(integer_proposals(10,d,r,1000),integer_proposals(10,dict(reversed(list(d.items()))),r,1000))
    def test_budget(self):
        d={0:500,1:500};r={0:900,1:900}
        with self.assertRaises(ValueError):integer_proposals(1,d,r,1000)
        self.assertEqual(r,{0:900,1:900})
    def test_exhaustion(self):
        x,d=integer_proposals(2,{0:2000},{0:900},1000);self.assertEqual(x,{0:2});self.assertEqual(cancel(d,[0],'exhausted'),({0:0},{'reason':'exhausted','cancelled_subunits':{0:900}}))
    def test_dry_and_reverse(self):
        for reason in ('dry','reversal'):
            self.assertEqual(cancel({0:500,1:10},[0],reason)[0],{0:0,1:10})
    def test_invalid(self):
        for stock,d,r,s in [(0,{0:1},{0:0},1000),(1,{0:-1},{0:0},1000),(1,{0:1},{0:1000},1000),(1,{0:1},{},1000),(1,{0:1},{0:0},0)]:
            with self.assertRaises(ValueError):integer_proposals(stock,d,r,s)
