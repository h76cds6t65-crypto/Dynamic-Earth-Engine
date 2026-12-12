import unittest,random
from src.m0 import Rejected
from src.reentry_audit_candidate import deficit_range
from tools.experiment_m0r170_reentry import science
class ReentryAudit(unittest.TestCase):
    def test_terminal_worlds(self):
        r=science();self.assertEqual((r['cases'],r['durable_rejects'],r['native_np_rejects'],r['native_event_rejects'],r['hypotheses']),(6,6,3,3,3));self.assertGreater(r['positive_hypotheses'],0)
    def test_exact_integer_interval(self):
        r=random.Random(170)
        for _ in range(200):
            a,d,p=r.randrange(1,1000),r.randrange(1,100000),r.randrange(101);cap=a*d*p//10**6;s=r.randrange(cap+1);valid=[x for x in range(p+1) if a*d*x//10**6==cap-s];expected=[valid[0],valid[-1]] if valid else None
            self.assertEqual(deficit_range(a,d,p,s),expected);self.assertEqual(deficit_range(a,d,p,s,integer=False),expected)
    def test_unrepresentable_growth_deficit(self):
        self.assertIsNone(deficit_range(100,100000000,400000,1999993000));self.assertEqual(deficit_range(100,100000000,400000,2000000000),[200000,200000])
    def test_invalid_input(self):
        for args in ((0,1,1,0),(1,1,1,-1),(1,1,1,1),(True,1,1,0),(1,1,1000001,0)):
            with self.assertRaises(Rejected):deficit_range(*args)
