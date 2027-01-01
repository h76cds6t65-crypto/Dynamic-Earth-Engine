# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction
import unittest

from sea_sources import NG,integer,reconcile,difference


def wire(q):
    return [hex(q.numerator),hex(q.denominator)]


def ng(n):
    return wire(Fraction(n,NG))


class Budget(unittest.TestCase):
    def setUp(self):
        self.r = dict(reset=[],solid=[
            ['E:a',0,0,0,1,ng(100),ng(6)],
            ['D:a',0,0,1,0,ng(2),ng(2)],
            ['T:0',0,1,1,1,ng(4),ng(3)],
            ['T:1',1,2,1,1,ng(2),ng(2)],
            ['B:2',1,2,0,0,ng(9),ng(9)]],
            dry=[['dry:b',['b',1],['b',0],wire(1)]])

    def scan(self,after=(11,0,2)):
        return reconcile(('a','b','c'),[2,3,0],{'c'},self.r,[10,0,0],after)

    def test_paid_transport_and_dry_units(self):
        row = self.scan()
        self.assertEqual([row[k] for k in ('erosion','deposition','dry_return',
                                           'storage_change','net_to_sea')],[6,2,1,1,2])
        self.assertEqual(row['demand',2],Fraction(100,NG))
        self.assertEqual(row['erosion',2],6)
        self.assertEqual(row['active',2],1)
        self.assertEqual([row['source',j] for j in (2,3)],[4,-1])

    def test_no_global_cancellation(self):
        with self.assertRaisesRegex(ValueError,'native suspended'):
            self.scan((10,0,3))

    def test_missing_dry_and_duplicate_source(self):
        self.r['dry'] = []
        with self.assertRaisesRegex(ValueError,'native suspended'):
            self.scan()
        self.r['solid'].append(self.r['solid'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):
            self.scan()

    def test_exact_lattice_and_opening_mask(self):
        with self.assertRaisesRegex(ValueError,'off lattice'):
            integer(wire(Fraction(1,2*NG)))
        self.r['solid'][0] = ['E:c',2,2,0,1,ng(0),ng(0)]
        with self.assertRaisesRegex(ValueError,'mask'):
            self.scan()

    def test_signed_return_and_difference(self):
        tx = dict(reset=[],solid=[['T:1',2,1,1,1,ng(1),ng(1)]],dry=[])
        row = reconcile(('a','b','c'),[2,3,0],{'c'},tx,[0,0,1],[0,1,0])
        self.assertEqual(row['net_to_sea'],-1)
        a = dict(ng=row,net_sources_by_bin_ng=[0]*25,requested_erosion_by_bin_kg=['0']*25)
        b = dict(a,net_sources_by_bin_ng=[1]*25)
        self.assertEqual(difference(a,a)['signed_ng']['net_to_sea'],0)
        with self.assertRaisesRegex(ValueError,'bins'):
            difference(a,b)


if __name__=='__main__':
    unittest.main(verbosity=2)
