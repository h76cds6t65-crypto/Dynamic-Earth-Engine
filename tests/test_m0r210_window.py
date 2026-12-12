import unittest
from copy import deepcopy

from src.event_window_candidate import estimate, window_pin
from src.m0 import Rejected, MAX
from src.natural import NS
from tools.experiment_m0r210_window import columns, check, certify, histories


class SoilWindow(unittest.TestCase):
    def setUp(self):
        self.s, _ = columns()[1]
        self.s['config'][:5]=[100,10**8,400000,123456,1]
        self.s['stocks'].update(surface=10**9,soil=1999993000)

    def test_fresh_fraction_and_integer_bounds(self):
        row=check(self.s,NS)
        self.assertEqual(row['deficit_ppm'],[2000007,10])
        self.assertEqual(row['available_ng'],2000007000)
        for sign in (-1,1):
            q=row['estimated_ng']+sign
            bad=dict(row,estimated_ng=q,delta_ng=dict(surface=-q,soil=q))
            with self.assertRaises(AssertionError):
                certify(self.s,NS,bad)

    def test_event_not_reset(self):
        self.s.update(event=[2000000000,200,200000],cumulative=200)
        self.s['stocks']['soil']=2000000200
        row=check(self.s,NS)
        self.assertEqual(row['deficit_ppm'],[200000,1])
        self.assertEqual(row['active_event'],self.s['event'])
        self.s['event'][1]=199
        with self.assertRaises(Rejected):
            check(self.s,NS)

    def test_finite_donor_and_pore(self):
        s=self.s
        s['stocks']['surface']=1
        self.assertEqual(check(s,NS)['estimated_ng'],1)
        s['config'][:5]=[1,3,500000,10**9,10**6]
        s['stocks'].update(soil=1,surface=99)
        row=check(s,NS)
        self.assertGreater(row['capillary_ng'][0],0)
        self.assertEqual(row['estimated_ng'],0)

    def test_window_and_domain(self):
        s=self.s
        pin=window_pin(s,NS)
        for k,x in [('support',['x']*4),('version',1),('tick',1)]:
            with self.assertRaises(Rejected):
                estimate(dict(s,**{k:x}),NS,pin)
        for end in [0,True,10**12+1]:
            with self.assertRaises(Rejected):
                estimate(s,end,window_pin(s,end))
        for k,x in [('version',MAX),('cumulative',MAX),('tick',False),('event',[0,0,True])]:
            with self.assertRaises(Rejected):
                check(dict(s,**{k:x}),NS)
        bad=deepcopy(s)
        bad['config'][4]=True
        with self.assertRaises(Rejected):
            check(bad,NS)

    def test_integral_and_near_unit_drive(self):
        s=self.s
        s['config'][3]=0
        self.assertEqual([check(s,t)['estimated_ng'] for t in (NS-1,NS,NS+1)], [99,100,100])
        s['config'][4]=0
        self.assertEqual(check(s,NS)['estimated_ng'],0)

    def test_forced_clock_counterexample_and_native_block(self):
        rows=histories()
        self.assertEqual([r['soil']['estimated_ng'] for r in rows],[0,0,0,0,100,100])
        self.assertEqual([r['whole_window_control_ng'] for r in rows],[0,0,0,0,200,200])
        self.assertEqual(sum(r['native']=='event deficit' for r in rows),3)
        self.assertTrue(all(r['terminal_refused'] and r['database_unchanged'] for r in rows))
