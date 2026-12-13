import unittest
from src import partition_reference as old, e049_sparse_gather as new
from src.m0 import Rejected
from tools.experiment_m0r253_e049 import main, commands, SEED
class E049(unittest.TestCase):
    def test_integrated(self):
        r=main();self.assertEqual(r['commits'],60);self.assertEqual(r['overlap_observations'],4);self.assertEqual(r['worker_faults'],4);self.assertEqual(r['residual_checks'],1340)
    def test_gather_equivalence(self):
        fn=lambda a:[(x,x*x) for x in a]
        for n in (0,1,2,7,16,65):
            for p in (1,2,7,64):
                for w in (1,2,4):
                    a=list(range(n));self.assertEqual(sorted(old.gather(a,p,w,fn)),sorted(new.gather(a,p,w,fn)))
    def test_rejection_and_exceptions(self):
        for p,w in [(0,1),(65,1),(1,0),(True,1),(1,17)]:
            with self.assertRaises(Rejected):new.gather([],p,w,list)
        def fail(a):raise RuntimeError('worker failed')
        for a,p,w in [([1],64,4),([1,2],64,4),([1,2],2,1)]:
            with self.assertRaisesRegex(RuntimeError,'worker failed'):new.gather(a,p,w,fail)
