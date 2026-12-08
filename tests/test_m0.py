import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from src.m0 import World, Rejected, intent, GENESIS, MAX

class Ledger(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(pathlib.Path(self.temp.name) / "world.sqlite")
        self.w = World(self.path)
    def tearDown(self):
        self.w.close()
        self.temp.cleanup()
    def count(self):
        return self.w.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    def reject(self, actor, p):
        before = self.w.snapshot(),self.count()
        with self.assertRaises(Rejected):
            self.w.transfer(actor,p)
        self.assertEqual(before,(self.w.snapshot(),self.count()))
        self.w.verify()
    def test_genesis(self):
        self.assertEqual(self.w.verify(),dict(tick=0,version=0,stock=GENESIS))
    def test_transfer_conserved(self):
        r = self.w.transfer("alice",intent())
        self.assertEqual(r["stock"],{"A":69000,"B":31000})
        self.assertEqual(sum(r["delta"].values()),0)
        self.assertEqual(self.w.verify()["version"],1)
    def test_idempotent(self):
        p=intent(); a=self.w.transfer("alice",p)
        self.assertEqual(a,self.w.transfer("alice",p)); self.assertEqual(self.count(),1)
    def test_conflict(self):
        self.w.transfer("alice",intent()); self.reject("alice",intent(amount=3))
    def test_unauthorized(self):
        self.reject("bob",intent())
    def test_invalid_envelope(self):
        for kwargs in (dict(unit="kg"),dict(schema=True),dict(owner="MAP"),dict(world="else"),dict(frame="else"),dict(extra=1),dict(kind="money")):
            with self.subTest(kwargs=kwargs): self.reject("alice",intent(**kwargs))
    def test_invalid_numbers(self):
        for value in (-1,0,1.0,True,MAX+1):
            with self.subTest(value=value): self.reject("alice",intent(amount=value))
    def test_overdraw(self):
        self.reject("alice",intent(amount=70001))
    def test_stale(self):
        self.w.transfer("alice",intent()); self.reject("alice",intent("t2",tick=2))
    def test_non_forward(self):
        self.w.transfer("alice",intent()); self.reject("alice",intent("t2",expected_version=1,tick=1))
    def test_competing_demand(self):
        self.w.transfer("alice",intent(amount=60000))
        self.reject("alice",intent("t2",amount=20000,expected_version=1,tick=2))
    def test_reopen(self):
        r=self.w.transfer("alice",intent()); self.w.close(); self.w=World(self.path)
        self.assertEqual(self.w.transfer("alice",intent()),r)
        self.w.transfer("bob",intent("t2",source="B",destination="A",amount=50,expected_version=1,tick=2))
        self.assertEqual(self.w.verify()["stock"],{"A":69050,"B":30950})
    def crash(self, where, code):
        self.w.close()
        cmd=[sys.executable,"-c","from src.m0 import World,intent; import sys; World(sys.argv[1]).transfer('alice',intent(),_crash=sys.argv[2])",self.path,where]
        try: p=subprocess.run(cmd,capture_output=True,timeout=10)
        finally: self.w=World(self.path)
        self.assertEqual(p.returncode,code,p.stderr)
    def test_crash_before(self):
        self.crash("before",71); self.assertEqual(self.count(),0); self.assertEqual(self.w.verify()["stock"],GENESIS)
        self.w.transfer("alice",intent()); self.assertEqual(self.count(),1)
    def test_crash_after(self):
        self.crash("after",72); self.assertEqual(self.count(),1)
        self.assertEqual(self.w.transfer("alice",intent())["stock"],{"A":69000,"B":31000}); self.assertEqual(self.count(),1)
    def test_corrupt_snapshot_rejected(self):
        self.w.db.execute("UPDATE stock SET grams=1 WHERE id='A'")
        with self.assertRaises(Rejected): self.w.verify()
    def test_corrupt_outbox_rejected(self):
        self.w.transfer("alice",intent()); self.w.db.execute("DELETE FROM outbox")
        with self.assertRaises(Rejected): self.w.verify()

if __name__ == '__main__': unittest.main()
