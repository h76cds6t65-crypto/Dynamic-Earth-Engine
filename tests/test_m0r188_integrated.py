import tempfile, unittest
from unittest.mock import patch
from src.streaming_history_candidate import StreamingWorld
from tools.experiment_m0r182_multidomain import fixture
from tools.experiment_m0r188_integrated import science, workload, large_requests
class IntegratedTests(unittest.TestCase):
    def test_science(self):
        r=science();self.assertEqual((r['small_views'],r['large_views'],r['rejected'],r['db_unchanged']),(18,6,10,4))
    def test_each_fresh_replays_all_domains(self):
        with tempfile.TemporaryDirectory() as d:
            data,mem,s,l=fixture(d);req=large_requests(data,mem);ref=workload(data,s,l,req,0,True);orig=StreamingWorld._advance;seen=[]
            def counted(w,*args,**kwargs):
                seen.append((w.identity,args[1]));return orig(w,*args,**kwargs)
            with patch.object(StreamingWorld,'_advance',counted):
                self.assertEqual(workload(data,s,l,req,1,True),ref)
                self.assertEqual(workload(data,s,l,req,1,True),ref)
                self.assertEqual(workload(data,s,l,req,1,False),ref)
            self.assertEqual(seen,[(d[6],q) for _ in range(2) for d in data for q in range(2)])
