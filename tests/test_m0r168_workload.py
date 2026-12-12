import tempfile, unittest
from dataclasses import replace
from src.m0 import Rejected
from src.coupled_workload_candidate import observe
from tools.experiment_m0r168_workload import run
class TestWorkload(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            r,m,_=run(d,3);self.assertEqual((r['commits'],r['stages'],r['snapshots']),(9,56,10));self.assertGreater(m['db_bytes'][-1],m['db_bytes'][0])
    def test_batch(self):
        with tempfile.TemporaryDirectory() as d:
            _,_,(_,_,_,i,h,c,req,v)=run(d,0)
            self.assertEqual(observe(c,i,h,req),v);self.assertEqual(observe(c,i,h,(),batched=False),[])
            for mode in (True,False):
                for cap,identity,head,requests in ((replace(c,pin='bad'),i,h,()),(c,'foreign',h,req),(c,i,'bad',req),(c,i,h,((0,0,13),)),(c,i,h,[])):
                    with self.assertRaises(Rejected):observe(cap,identity,head,requests,batched=mode)
