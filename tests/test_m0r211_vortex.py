import unittest
from fractions import Fraction as F

from tools.experiment_m0r211_vortex import (
    DEN, SLOPES, T, case, exact, fields, fixture, frame, screen,
)


def point(x,y,t,slope):
    """Conservative reference from unscaled coordinates in SI."""
    a,b = [-F(981,100)*F(str(s)) for s in slope]
    X,Y = x-2-a*t*t/2,y+2-b*t*t/2
    u,v = a*t-Y/16,b*t+X/16
    h = F(1,5)+(X*X+Y*Y)/(512*F(981,100))
    p = F(981,200)*h*h
    return (h,h*u,h*v), (h*u,h*u*u+p,h*u*v), (h*v,h*u*v,h*v*v+p), (0,h*a,h*b)


class Vortex(unittest.TestCase):
    def test_conservative_equations(self):
        # Centered derivative exact on these polynomials (degree at most six in t).
        for slope in SLOPES:
            loc = (F(5,4),F(-7,4),F(1,50))
            def derivative(axis,field,j):
                total = 0
                for i,c in enumerate((-1,9,-45,0,45,-9,1)):
                    v=list(loc)
                    v[axis] += F(i-3,1000)
                    total += c*point(*v,slope)[field][j]
                return total*1000/60
            for j,source in enumerate(point(*loc,slope)[3]):
                self.assertEqual(derivative(2,0,j)+derivative(0,1,j)+derivative(1,2,j),source)

    def test_square_against_direct_product_quadrature(self):
        # Simpson weights along both axes integrate a cubic exactly.
        for slope in SLOPES:
            for t in (0,T):
                poly=((2000,-2000),(2000,-4000),(4000,-4000),(4000,-2000))
                v=exact(poly,frame(slope,t))
                for j in range(3):
                    result=sum(wa*wb*point(1+F(i,2),-1-F(k,2),F(str(t)),slope)[0][j]
                               for i,wa in enumerate((1,4,1)) for k,wb in enumerate((1,4,1)))
                    self.assertEqual(F(v[j],120*DEN[j]),result/36)
        with self.assertRaises(ValueError):
            exact(poly[:3]+((3900,-2000),),frame(SLOPES[0],0))

    def test_triangle_partition_and_immutable_reuse(self):
        _,square=fixture(8,'square')
        _,full=fixture(8,'full')
        for s in SLOPES:
            motion=frame(s,T)
            for key,(_,poly) in square.items():
                q=exact(poly,motion)
                sub=[exact(full[f'{key}/t{i}'][1],motion) for i in range(4)]
                self.assertEqual(tuple(4*z for z in q), tuple(map(sum,zip(*sub))))
        self.assertEqual(fields(full),fields(full,True))

    def test_gate_rejects_equal_errors_tiny_values_and_wall(self):
        def row(n,q,r=.1,hits=0):
            return dict(n=n,q=q,h=1,relative_q=r,relative_increment=.2,kind='mixed',
                        slope=SLOPES[0],wall=dict(core_hits=hits))
        for c in (row(32,2), row(32,1e-15), row(32,1,.2501),row(32,1,hits=1)):
            self.assertFalse(screen([row(8,3),row(16,2),c])['passed'])

    def test_native_mixed_core(self):
        group=[case(n,'mixed',SLOPES[1]) for n in (8,16,32)]
        self.assertTrue(screen(group)['passed'])
        self.assertTrue(all(r['area']==4 and r['q']>0 for r in group))
