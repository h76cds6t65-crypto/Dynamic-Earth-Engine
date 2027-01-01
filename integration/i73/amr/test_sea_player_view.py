# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from dataclasses import replace
import unittest

from sea_player_view import MS, Seat, Notice, allowed
from sea_uniform_cut import compare_uniform

class TestAccess(unittest.TestCase):
    def setUp(self):
        self.viewer=Seat('A','resident',4,'L1',7*MS,'restore-a')
        self.row=Notice('A','resident',4,'L1',5,6,7*MS,'restore-a')

    def query(self, viewer=None, rows=None, seq=5):
        return allowed(viewer or self.viewer,rows if rows is not None else [self.row],
                       'L1',seq,5,'restore-a')

    def test_exact_arrival_and_resend(self):
        self.assertEqual(self.query(rows=[self.row]*2),{6})
        with self.assertRaises(PermissionError):
            self.query(replace(self.viewer,now_ns=7*MS-1))

    def test_user_role_area_history(self):
        for field,value in [('actor','B'),('role','observer'),('role','admin'),
                            ('location',8),('location',False),('world','L2'),('writer','other')]:
            with self.subTest(field=field,value=value),self.assertRaises(PermissionError):
                self.query(replace(self.viewer,**{field:value}))

    def test_future_invalid_and_missing(self):
        for row in [dict(seq=8),dict(seq=4),dict(arrival_ns=1),dict(arrival_ns=7*MS+1),
                    dict(cell=-1),dict(cell=25),dict(cell=True),dict(writer='other')]:
            with self.subTest(row=row),self.assertRaises(PermissionError):
                self.query(rows=[replace(self.row,**row)])
        for seq in (0,1.0,True,8,1001):
            with self.assertRaises(PermissionError):
                self.query(seq=seq)
        with self.assertRaises(PermissionError):
            self.query(rows=[])

    def test_reconnect_recalculates_visible_set(self):
        expanded=[self.row,replace(self.row,cell=7)]
        self.assertEqual(self.query(rows=expanded),{6,7})
        self.assertEqual(self.query(),{6})
        with self.assertRaises(PermissionError):
            self.query(replace(self.viewer,location=12),expanded)

    def test_reject_ambiguous_identity_and_wrong_support(self):
        for actor in (True,1,'  '):
            with self.subTest(actor=actor),self.assertRaises(PermissionError):
                self.query(replace(self.viewer,actor=actor),[replace(self.row,actor=actor)])
        for n in (10,5.0,-5):
            with self.assertRaises(PermissionError):
                allowed(self.viewer,[self.row],'L1',5,n,'restore-a')
        with self.assertRaises(PermissionError):
            allowed(replace(self.viewer,writer=''),[replace(self.row,writer='')],'L1',5,5,'')

    def test_move_handoff_and_return(self):
        rows=[self.row,replace(self.row,actor='B',cell=7),
              replace(self.row,location=7,cell=9,arrival_ns=8*MS),
              replace(self.row,role='observer',cell=10)]
        moved=replace(self.viewer,location=7)
        with self.assertRaises(PermissionError):
            self.query(moved,rows)
        self.assertEqual(self.query(replace(moved,now_ns=8*MS),rows),{9})
        self.assertEqual(self.query(replace(self.viewer,actor='B'),rows),{7})
        self.assertEqual(self.query(replace(self.viewer,role='observer'),rows),{10})
        self.assertEqual(self.query(self.viewer,rows),{6})


class TestUniform(unittest.TestCase):
    def run_case(self,values,closed=True):
        bins=[[0]*6 for _ in range(25)]
        return compare_uniform({'L'+str(f):(dict(factor=f,cut_closure='PASS' if closed else 'FAIL',
            initial_cut_net=dict(solid_ng=str(v))),bins,bins) for f,v in zip((1,2,4),values)})

    def test_signed_and_absolute(self):
        result=self.run_case([-15,-8,-10])
        self.assertEqual(result['gap_over_abs_fine_percent'],20)
        self.assertTrue(result['strictly_smaller_difference'])
        self.assertEqual(result['formal'],'NOT_ADMITTED')
        self.assertEqual(result['original_gate'],'NOT_RUN')

    def test_zero_fine_and_equal_gap(self):
        r=self.run_case([0,1,0])
        self.assertIsNone(r['gap_over_abs_fine_percent'])
        self.assertFalse(r['strictly_smaller_difference'])

    def test_missing_and_open(self):
        for v,ok in [([1,2],True),([1,2,3],False)]:
            with self.assertRaises((ValueError,RuntimeError,AssertionError)):
                self.run_case(v,ok)

if __name__=='__main__':
    unittest.main()
