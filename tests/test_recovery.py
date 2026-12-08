import pathlib, tempfile, unittest
from src.m0_v2 import World,intent,Rejected,GENESIS
from src.recovery import recover_copy
class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.src=pathlib.Path(self.tmp.name)/'source.db'; self.dst=self.src.with_name('recovered.db')
    def tearDown(self): self.tmp.cleanup()
    def create(self,corrupt=None,checkpoint=True):
        w=World(self.src)
        try:
            p=intent(); receipt=w.transfer('alice',p,1)
            if checkpoint: w.checkpoint()
            w.rotate_lease(); w.transfer('bob',intent('t2',source='B',destination='A',expected_version=1,tick=2),2)
            if corrupt: w.db.execute(corrupt)
            return receipt
        finally: w.close()
    def test_checkpoint_tail_recovery(self):
        receipt=self.create("UPDATE stock SET grams=0 WHERE id='A'")
        before=self.src.read_bytes(); s=recover_copy(self.src,self.dst)
        self.assertEqual(self.src.read_bytes(),before); self.assertEqual(s,dict(tick=2,version=2,stock=GENESIS))
        w=World(self.dst)
        try: self.assertEqual(w.transfer('alice',intent(),2),receipt); self.assertEqual(w.verify(),s)
        finally: w.close()
    def test_genesis_fallback(self):
        self.create("UPDATE meta2 SET tick='bad'",checkpoint=False)
        self.assertEqual(recover_copy(self.src,self.dst)['tick'],2)
    def test_corrupt_journal_refused(self):
        self.create("UPDATE events SET hash='bad' WHERE version=1")
        before=self.src.read_bytes()
        with self.assertRaises(Rejected): recover_copy(self.src,self.dst)
        self.assertFalse(self.dst.exists()); self.assertEqual(self.src.read_bytes(),before)
    def test_existing_destination_refused(self):
        self.create(); self.dst.write_bytes(b'preserve')
        with self.assertRaises(FileExistsError): recover_copy(self.src,self.dst)
        self.assertEqual(self.dst.read_bytes(),b'preserve')
