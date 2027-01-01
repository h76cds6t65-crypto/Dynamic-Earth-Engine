# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction as F
import unittest
from sea_donor import components, account, digest, pooled, payload, flush, explain, NG
from collections import Counter
from unittest.mock import patch


def wire(v):
    return [hex(v.numerator),hex(v.denominator)]


class Donor(unittest.TestCase):
    def test_fixed_water_and_dilution(self):
        stocks = (F(),F(5),F(-1),F(),F(2))
        a = (F(3),F(1,2),stocks)
        b = (F(1),F(1,4),stocks)
        self.assertEqual(components(a,b),[0,0,0,0,0,-3,-3])
        self.assertEqual(components(b,a),[-x for x in components(a,b)])

    def test_cancellation(self):
        a = (F(1),F(1),(F(),)*5)
        b = (F(1),F(1),(F(),F(12),F(-3),F(-2),F(-7)))
        self.assertEqual(components(a,b),[0,12,-3,-2,-7,0,0])
        with self.assertRaises(ValueError):
            explain([{(1,2):a}],[{(2,1):b}])

    def test_paid_separate_from_request(self):
        def row(k,i,j,n):
            return [k+':x',i,j,0,0,wire(F(n+1,NG)),wire(F(n,NG))]
        ledger = [Counter() for _ in range(25)]
        tr = dict(solid=[row('E',0,0,4),row('D',0,0,2),row('T',0,1,8),
                         row('T',1,2,7),row('B',2,1,1)])
        raw = account(ledger,[10,10,5],tr)
        self.assertEqual(raw[10],[F(5,NG),F(3,NG)])
        self.assertEqual(ledger[10],{'erosion':4,'deposition':-2,'transport':-7})
        self.assertEqual(ledger[5]['transport'],7)
        self.assertEqual(pooled([10,10,5],[6,8,1])[10],14)

    def test_wrong_native_demand(self):
        with self.assertRaises(ValueError):
            payload((F(),)*4,F(1),F())
        source = [[[F(),F()]]]
        with patch('sea_donor.demand',return_value={(0,'E'):F(1)}):
            with self.assertRaisesRegex(ValueError,'native M268'):
                flush([{}],[(0,0,0)],source,[])
        self.assertNotEqual(digest(source),digest([[[F(),F(1,NG)]]]))
