# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction as F
from types import SimpleNamespace
import unittest

from sea_energy import FIELDS,gradient,mechanical,row_terms,transport


def wire(x):
    return [hex(x.numerator),hex(x.denominator)]


class Energy(unittest.TestCase):
    def test_secant_through_dry_and_wet(self):
        for a in (F(1),F(1,4)):
            for z in (F(-4),F(2,3)):
                states = [tuple(map(F,row)) for row in ((0,0,0),(1,2,-1),(3,0,2))]
                for left in states:
                    for right in states:
                        work = sum(g*(y-x) for g,x,y in zip(gradient(left,right,z,a),left,right,strict=True))
                        self.assertEqual(work,mechanical(right,z,a)-mechanical(left,z,a))
        with self.assertRaisesRegex(ValueError,'dry momentum'):
            mechanical((F(),F(1),F()),F(),F(1))

    def test_friction_and_pore(self):
        zero = wire(0)
        params = dict(a=F(1),z=F(),z1=F(1,10),initial=(F(2),F(2),F()),
            final=(F(1),F(1,2),F()),rain=F(),delta=[F()]*3,side=[F()]*2,wall=[F()]*2,
            local=[zero,zero,zero,wire(1),wire(F(1,10))],rounding=[zero,zero],
            drag=[wire(F(1,2)),[wire(-1),zero],wire(750)])
        values,(start,end) = row_terms(**params)
        self.assertEqual(sum(values),end-start)
        self.assertEqual(dict(zip(FIELDS,values))['drag'],-750)
        for bad,reason in ((dict(drag=[wire(F(1,2)),[wire(-1),zero],wire(749)]),'drag energy'),
                           (dict(z1=F()),'bed or pore'),(dict(rounding=[wire(1),zero]),'water or momentum')):
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,reason):
                row_terms(**(params|bad))

    def test_sided_momentum_and_reflecting_boundary(self):
        mesh = SimpleNamespace(faces=[(0,1),(0,None)])
        left = list(map(wire,(1,2,0,0)))
        right = list(map(wire,(1,4,0,0)))
        wall = list(map(wire,(0,-2,0,0)))
        faces = [[0,1,left,right],[0,None,wall,wall]]
        delta,side,walls,outgoing = transport(mesh,faces,2)
        self.assertEqual(delta,[[-1,0,0],[1,4,0]])
        self.assertEqual(side,[[1,0],[1,0]])
        self.assertEqual(walls,[[2,0],[0,0]])
        self.assertEqual(outgoing,[1,0])
        with self.assertRaisesRegex(ValueError,'exterior'):
            transport(mesh,[faces[0],[0,None,left,left]],2)
        with self.assertRaisesRegex(ValueError,'face identity'):
            transport(mesh,[[0,1,left,wall],faces[1]],2)
        with self.assertRaises(ValueError):
            transport(mesh,faces[:1],2)


if __name__=='__main__':
    unittest.main()
