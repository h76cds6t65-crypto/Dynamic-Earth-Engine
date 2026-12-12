import unittest
from decimal import Decimal
from src.m0 import Rejected
from src.natural import NS
from src.temporal_refinement_candidate import reference,DIVISIONS
from tools.experiment_m0r165_time import case,clock_audit,science

class TemporalRefinement(unittest.TestCase):
    def test_science(self):
        a=science();self.assertEqual(a['cases'],63);self.assertEqual(a['native_pairs'],1143);self.assertTrue(a['np_reentry_rejected'])
    def test_prior_failure(self):
        self.assertEqual([case(10**6,NS,n)['rain_ng'] for n in (1,2)],[1000000,750000])
    def test_floor_stall(self):
        self.assertEqual(case(1,NS,1)['rain_ng'],1);self.assertEqual(case(1,NS,64)['rain_ng'],0)
    def test_equal_time_constant_infiltration(self):
        a=[case(0,NS,n,10**8) for n in DIVISIONS];self.assertEqual({r['infiltration_ng'] for r in a},{10**8});self.assertEqual({r['final']['tick'] for r in a},{2*NS})
    def test_reference_domains_and_equivalence(self):
        a=(10**6,0,2*10**9,4*10**9,100,10**6,NS)
        for n in DIVISIONS:self.assertEqual(reference(*a,n,integer=False),reference(*a,n,integer=True))
        for n in (0,3,True,128):
            with self.assertRaises(Rejected):reference(*a,n)
        r=reference(*a,64);self.assertLess(abs(Decimal(r['native_error_ng'])),3000)
    def test_stage_contracts(self):
        self.assertEqual([len(a['stages']) for a in clock_audit()],[2,5,6,8])
