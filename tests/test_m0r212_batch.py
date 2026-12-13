import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from src.m0 import Rejected
from src.multi_commit_candidate import BatchWorld
from tools.experiment_m0r212_batch import fixture, run
from tools.experiment_m0r166_physical_durable import dump


class BatchTests(unittest.TestCase):
    def test_matched_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d); f = fixture(p, 2, 8)
            self.assertEqual(run(p/'a',f,'serial'),run(p/'b',f,'defer'))
    def test_partial_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); c,s,_,cmds,_,_=fixture(p,0,1)
            with closing(BatchWorld(p/'a',c,s)) as w:
                before=dump(w)
                for defer in (False,True):
                    with self.assertRaises(Rejected):w.execute_group([cmds[0],dict(cmds[1],before='bad')],defer_head=defer)
                    self.assertEqual(dump(w),before)
                    self.assertEqual(w.verify(),s)
    def test_groups_and_retry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);c,s,final,cmds,receipts,_=fixture(p,1,8)
            with closing(BatchWorld(p/'a',c,s)) as w:
                for bad in ([],[cmds[0]]*129, 'bad'):
                    with self.assertRaises(Rejected):w.execute_group(bad)
                self.assertEqual(w.execute_group(cmds[:3]),receipts[:3])
                self.assertEqual(w.execute_group(cmds[2:]+cmds[:1],defer_head=True),receipts[2:]+receipts[:1])
                self.assertEqual(w.verify(),final)
                self.assertEqual(w._head()[2],len(cmds))
