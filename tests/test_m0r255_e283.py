import tempfile,unittest
from pathlib import Path
from src.e283_receipt_clock import encode_ticks
from src.deep_frame_reference import MAX_NS
from tools.experiment_m0r255_e283 import run
class E283(unittest.TestCase):
    def test_integrated_native(self):
        with tempfile.TemporaryDirectory() as td:
            r=run(Path(td));self.assertEqual((r['commits'],r['checks'],r['rejected'] if 'rejected' in r else r['rejections']),(10,232,92))
    def test_encoding_equivalence(self):
        for a in (0,10**25,MAX_NS-3):
            ts=[0,1,2,3,1,0];self.assertEqual(encode_ticks(a,ts,memo=True),tuple(str(a+t).zfill(31) for t in ts));self.assertEqual(encode_ticks(a,ts),encode_ticks(a,ts,memo=True))
    def test_encoding_rejects(self):
        for memo in (False,True):
            for a,ts in ((MAX_NS,[0,1]),(0,[True]),(0,[-1]),(0,[1.0]),(True,[0])):
                with self.assertRaises(ValueError):encode_ticks(a,ts,memo=memo)
