from fractions import Fraction as F
import unittest,math
from src.manning_sheet_candidate import step,sheet_mass
from src.dynamic_manning import RHO_NG
from tools.experiment_m0r35_sensitivity import front,periodic

class TestSheet(unittest.TestCase):
    def test_formula(self):
        w,h,s,n,t=F(1,2),F(1,50),F(1,100),F(3,200),F(1,512)
        expected=float(w)*float(h)**(5/3)*math.sqrt(float(s))/float(n)*float(t)*RHO_NG
        self.assertLessEqual(abs(sheet_mass(w,h,s,n,t)-expected),1.0)
    def test_variable_bed_lake(self):
        bed=(F(0),F(1,100),F(2,100),F(3,100));cap=F(1,4)*RHO_NG
        stock=tuple(int((F(1,20)-z)*cap) for z in bed)
        after,r=step(2,2,bed,stock,F(1,2),F(3,200),F(1,512))
        self.assertEqual(after,stock);self.assertTrue(all(q==0 for _,_,q in r['faces_ng']))
    def test_sill(self):
        stock=(10**12,0);after,r=step(1,2,(0,F(1,10)),stock,F(1,2),F(3,200),F(1,512))
        self.assertEqual(after,stock);self.assertEqual(r['faces_ng'],((0,1,0),))
    def test_transpose(self):
        b=(0,F(1,100),0,F(1,50),0,F(1,100));m=(10**12,2*10**12,3*10**12,4*10**12,5*10**12,0)
        transpose=lambda a,rows,cols:tuple(a[i*cols+j] for j in range(cols) for i in range(rows))
        a,_=step(2,3,b,m,F(1,2),F(3,200),F(1,512));c,_=step(3,2,transpose(b,2,3),transpose(m,2,3),F(1,2),F(3,200),F(1,512))
        self.assertEqual(transpose(a,2,3),c);self.assertEqual(sum(a),sum(m))
    def test_overdraw(self):
        b=(0,0);m=[10**12,0];before=m.copy()
        with self.assertRaises(ArithmeticError):step(1,2,b,m,F(1,2),F(3,200),1000)
        self.assertEqual(m,before)
    def test_front(self):
        r=front(F(1,512));self.assertEqual(r['water_residual_ng'],0);self.assertGreater(r['wet_cells'][-1],r['wet_cells'][0]);self.assertGreaterEqual(r['min_stock_ng'],0)
    def test_small_periodic_reference(self):
        r=periodic(F(1),F(1,4096),1e-6);self.assertEqual(r['water_residual_ng'],0);self.assertEqual(r['max_boundary_difference_ng'],0);self.assertLess(r['normalized_discrete_rmse'],1e-5)
    def test_invalid(self):
        with self.assertRaises(ValueError):step(2,2,(0,)*4,(0,0,0,-1),F(1,2),F(3,200),F(1,512))
