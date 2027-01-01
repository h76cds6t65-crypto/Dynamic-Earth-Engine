# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Run with M1_ROOT and production import paths. No private world required."""
from fractions import Fraction as F
import os
from pathlib import Path
import unittest

from sea_nearface import (ZERO, PAIRS, CUT, DT, LocalBasin, split, slopes,
                          patch, advance, collect, compare, seal, partition, distribute, NG, Tracer)


class NearFace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = LocalBasin(Path(os.environ['M1_ROOT']).resolve(),1)
        cls.mesh,cls.owners = patch()

    def test_direction_mass_and_concentration(self):
        p = tuple(map(F,(6,1,3,12)))
        a,limited = split(p,(F(1),F(-3),F()),(F(2),F(),F(1)))
        self.assertFalse(limited)
        self.assertEqual([r[0]*4 for r in a],[7,9,3,5])
        self.assertTrue(all(r[3]==2*r[0] for r in a))
        self.assertEqual(tuple(map(sum,zip(*a))),p)

    def test_dry_negative_and_limiter(self):
        p = (F(1),F(),F(),F(1))
        for parent in (p,(F(),)*4):
            a,limited = split(parent,(F(1),F(2),F(3)),ZERO)
            self.assertTrue(limited)
            self.assertEqual(a,[tuple(v/4 for v in parent)]*4)
        for bad in ((0,1,0,0),(0,0,0,1),(-1,0,0,0),(1,0,0,-1)):
            with self.assertRaises(ValueError):
                split(tuple(map(F,bad)),ZERO,ZERO)

    def test_still_lake_wet_dry_and_wall(self):
        from src.e018_subcycle import uniform_bed_diagnostic
        for bed in (tuple(F(i%3,8) for i in range(100)),
                    tuple(F(i%3) for i in range(100))):
            x = tuple((max(F(),1-z)/4,F(),F(),F()) for z in bed)
            rs,cfl = advance(self.mesh,x,bed)
            self.assertEqual(uniform_bed_diagnostic(self.mesh,x,DT,1,bed)[0],x)
            self.assertTrue(all(not r[2][0] for r in rs))
            self.assertLess(cfl,.4)

    def test_donor_budget_and_signed_ownership(self):
        from src.e018_subcycle import finish_exact
        x = ((F(1),F(),F(),F()),)
        with self.assertRaisesRegex(ValueError,'donor budget'):
            finish_exact(x,[(F(),)*4],[F(2)])
        bed = (F(),)*100
        rs,_ = advance(self.mesh,x*100,bed)
        self.assertEqual(collect(self.mesh,self.owners,rs,2),((0,0),)*40)
        for rows in (rs[:-1],rs[:1]+rs,rs[1:2]+rs[1:]):
            with self.assertRaises(ValueError):
                collect(self.mesh,self.owners,rows,2)
        self.assertEqual(len(PAIRS),40)
        self.assertEqual(sum(map(abs,CUT)),4)

    def test_tracer_restrict_and_dry(self):
        unit = F(1,NG)
        self.assertEqual(distribute(unit,[F()]*4,[F(1)]*4),(unit,0,0,0))
        self.assertEqual(distribute(unit,[4*unit]*4,[F(),F(1),F(),F()]),(0,unit,0,0))
        self.assertEqual(distribute(2*unit,[0,3*unit,unit,0],[F(1)]*4),(0,2*unit,0,0))
        for mass in (unit/2,-unit):
            with self.assertRaises(ValueError):
                distribute(mass,[F()]*4,[F(1)]*4)
        with self.assertRaises(ValueError):
            distribute(unit,[F()]*4,[F()]*4)

    def test_passive_transport(self):
        tracer = Tracer(self.owners)
        a = tuple((F(2 if i%10<6 else 1),F(),F(),F(i%2)) for i in range(100))
        rs,cfl = advance(self.mesh,a,(F(),)*100)
        tracer.push(self.mesh,self.owners,a,rs,cfl)
        self.assertEqual(sum(tracer.prev),50)
        self.assertEqual(len(tracer.rows[0]),40)
        self.assertTrue(any(s for w,s in tracer.rows[0]))

    def test_history_shape(self):
        mesh = self.model.compact.core.surface.mesh
        self.assertEqual(slopes(mesh,None,None),[[list(ZERO)]*2]*25)
        with self.assertRaises(ValueError):
            slopes(mesh,None,[])
        with self.assertRaises(ValueError):
            seal([])

    def test_water_vs_concentration(self):
        # A 2 m³ increase at unchanged 5 kg/m³ equals 10 kg.
        a,b = tuple(map(F,(2,5,10,10))),tuple(map(F,(4,5,20,20)))
        self.assertEqual(partition(a,b),(10,0,0,0,10))
        c = tuple(map(F,(4,7,29,28)))
        self.assertEqual(partition(b,c),(0,8,1,-1,8))
        self.assertEqual(partition(a,c),tuple(-z for z in partition(c,a)))

    def test_absolute_before_summing(self):
        rows = [((0.,0.),)*40]*1000
        other = rows.copy()
        other[1] = tuple((1. if a==10 else -1. if b==10 else 0.,0.) for a,b in PAIRS)
        self.assertNotEqual(seal(other),seal(rows))
        d = compare(rows,other,rows)
        self.assertEqual(d['second']['bin10']['water_m3']['trial'],3.)
        self.assertIsNone(d['full']['all']['water_m3']['trial_over_native'])
        self.assertEqual(d['second_half']['all']['water_m3']['trial'],0.)


if __name__=='__main__':
    unittest.main()
