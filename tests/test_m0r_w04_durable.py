import tempfile,unittest
from pathlib import Path
from src.m0 import Rejected
from src.swe_durable_candidate import World,command
from tools.experiment_m0r62_bridge import fixture
from tools.experiment_m0r85_durable import experiment

class Durable(unittest.TestCase):
    def test_full_process_recovery(self):
        r=experiment(); self.assertTrue(r['schema19_unchanged']); self.assertEqual(r['screen'],'PASS_BOUNDED_ISOLATED_NOT_ACTIVATED')
        for case in r['cases']:
            self.assertEqual(case['crash_exit_codes'],[81,82]); self.assertEqual(case['ledger_residuals_ng'],[0]*4); self.assertEqual(case['rejected'],3); self.assertEqual(len(case['corrupt_rejected']),4)
    def test_identity_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'world.db'; w=World(path,fixture()); w.close()
            with self.assertRaisesRegex(Rejected,'identity'): World(path,fixture(True))
    def test_actor_and_envelope(self):
        w=World(':memory:',fixture()); self.addCleanup(w.close); before=w.snapshot()
        for actor,p in [('other',command('a',0,10**7)),('coordinator',dict(command('a',0,10**7),schema=19)),('coordinator',command('a',False,10**7))]:
            with self.assertRaises(Rejected): w.execute(actor,p)
            self.assertEqual(w.snapshot(),before)
    def test_checkpoint_idempotent(self):
        w=World(':memory:',fixture()); self.addCleanup(w.close); a=w.checkpoint(); self.assertEqual(w.checkpoint(),a); self.assertEqual(w.db.execute('SELECT COUNT(*) FROM swe_checkpoint').fetchone()[0],1)
    def test_invalid_genesis_clock(self):
        with self.assertRaises(Rejected): World(':memory:',dict(fixture(),tick=1))
