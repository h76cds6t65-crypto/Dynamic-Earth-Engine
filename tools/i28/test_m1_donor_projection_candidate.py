import itertools, random, unittest
from fractions import Fraction as F
from m1_donor_projection_candidate import project_donor

class DonorProjection(unittest.TestCase):
    def test_observed_557ms(self):
        rows=[('E',158091665.63246083),('B0',4323879681.738964),('B1',5182011194.628574)]
        stock=9663982542
        self.assertEqual(sum(round(v) for _,v in rows),stock+1)
        self.assertEqual(dict(project_donor(stock,rows)),{'E':158091666,'B0':4323879682,'B1':5182011194})
    def test_true_overdraw_rejected(self):
        for stock,rows in [(1,[('x',F(1001,1000))]),(2,[('x',2),('y',1)]),(0,[('x',F(1,100))])]:
            with self.assertRaises(ValueError): project_donor(stock,rows)
    def test_invalid(self):
        for rows in [[('x',-1)],[('x',1),('x',0)],[('x',float('nan'))],[('x',True)]]:
            with self.assertRaises(ValueError): project_donor(2,rows)
    def test_tie_and_order(self):
        r=[('z',F(3,2)),('a',F(3,2))]
        self.assertEqual(project_donor(3,r),(('a',1),('z',2)))
        self.assertEqual(project_donor(3,r[::-1]),project_donor(3,r))
    def test_random_exhaustive_oracle(self):
        rng=random.Random(280557)
        for _ in range(10000):
            vals=[F(rng.randrange(51),10) for _ in range(rng.randrange(1,6))]
            stock=-(-sum(vals).numerator//sum(vals).denominator)+rng.randrange(2)
            rows=list(zip(map(str,range(len(vals))),vals)); actual=project_donor(stock,rows); p=tuple(q for _,q in actual)
            self.assertEqual(actual,project_donor(stock,rows[::-1]))
            self.assertLessEqual(sum(p),stock)
            options=[tuple({int(q),-(-q.numerator//q.denominator)}) for q in vals]
            def err(x):return sum((a-b)**2 for a,b in zip(x,vals))
            self.assertEqual(err(p),min(err(x) for x in itertools.product(*options) if sum(x)<=stock))
            if sum(map(round,vals))<=stock:self.assertEqual(p,tuple(map(round,vals)))
if __name__=='__main__':unittest.main()
