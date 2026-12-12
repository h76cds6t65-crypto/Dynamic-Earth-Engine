import tempfile
import unittest
from unittest.mock import patch
from src.streaming_history_candidate import StreamingWorld
from tools.experiment_m0r198_delivery import science, payload, bundle


class Delivery(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(science()['rejected'],9)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as root:
            b = bundle(root,5)
            orig,seen = StreamingWorld._advance,[]
            def track(w,*args,**kwargs):
                seen.append((w.identity,args[1]))
                return orig(w,*args,**kwargs)
            with patch.object(StreamingWorld,'_advance',track):
                self.assertEqual(payload(b,True,'joined'),payload(b,False,'sparse'))
            self.assertEqual(seen,[(d[6],i) for d in b[0] for i in range(2)])
