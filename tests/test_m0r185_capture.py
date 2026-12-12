import tempfile,unittest
from unittest.mock import patch
from src.m0 import digest,Rejected
from src.physical_durable_candidate import World
from src.streaming_history_candidate import StreamingWorld
from src.committed_map_candidate import capture
from src.streaming_capture_candidate import capture_streaming
from tools.experiment_m0r175_history import case
from tools.experiment_m0r185_capture import build,run,science

class CaptureTests(unittest.TestCase):
    def test_science_and_corruptions(self):
        r=science();self.assertEqual([v['commits'] for v in r['records']],[2,9,33,65]);self.assertEqual(sum(v['stages'] for v in r['records']),662);self.assertEqual(r['rejected'],80)
    def test_empty_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,_=case(0);p=d+'/empty.db';w=World(p,c,s);w.checkpoint();w.close()
            self.assertEqual(capture(p,c,s,digest(s)),capture_streaming(p,c,s,digest(s)))
            with self.assertRaises(Rejected):capture_streaming(p,c,s,'bad')
    def test_every_call_replays_full_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            a=build(d,0,8);ref=run(a,capture);original=StreamingWorld._advance;count=[]
            def counted(self,*args,**kwargs):
                count.append(args[1]);return original(self,*args,**kwargs)
            with patch.object(StreamingWorld,'_advance',counted):
                self.assertEqual(run(a,capture_streaming),ref);self.assertEqual(run(a,capture_streaming),ref)
            self.assertEqual(count,list(range(9))*2)
