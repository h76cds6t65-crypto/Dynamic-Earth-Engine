import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch
from dataclasses import replace
from pathlib import Path
from src.civilization_store_candidate import Store, canonical
from src.civilization_coupling_candidate import genesis, step
from src.trade_candidate import Route
from test_m0r_civilization_coupling import REQ, run
from tools.experiment_m0r41_food import fixture
from tools.experiment_m0r44_population import EVENTS, CEILINGS

KEY = b'public test fixture only, not secret!'


def initial():
    return genesis(fixture(), (Route('A','B',300000,2),))


def opened(path, create=False):
    return Store(path, 'test-world', KEY, initial(), create=create)


def first(s):
    return s.submit('s1',0,EVENTS,(REQ,),CEILINGS)


class Persistence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'world.db'
        self.s = opened(self.path, True)

    def test_three_seasons_reopen_exact(self):
        pure, receipts = run()
        result = first(self.s)
        self.assertEqual(canonical(result[1]), canonical(receipts[0]))
        for i in (1,2):
            s=opened(self.path)
            self.assertEqual(canonical(s.submit('s'+str(i+1),i,(),(),CEILINGS)[1]),canonical(receipts[i]))
        self.assertEqual(opened(self.path).head()[0],pure)
        self.assertEqual(opened(self.path).head()[1][0],3)
        self.assertEqual(first(opened(self.path)),result)
        self.assertEqual(opened(self.path).head()[1][0],3)

    def test_conflict_stale_invalid_atomic(self):
        first(self.s); before=self.s.head()
        with self.assertRaisesRegex(ValueError,'conflict'): self.s.submit('s1',0,(),(),CEILINGS)
        with self.assertRaisesRegex(ValueError,'stale'): self.s.submit('other',0,(),(),CEILINGS)
        with self.assertRaises(ValueError): self.s.submit('s2',1,(),(replace(REQ,id='other',grams=999999),),CEILINGS)
        self.assertEqual(self.s.head(),before)

    def test_concurrent_same_head(self):
        def attempt(i):
            try: return opened(self.path).submit(str(i),0,(),(),CEILINGS)[0]
            except ValueError: return 0
        with ThreadPoolExecutor(2) as p: result=list(p.map(attempt,(1,2)))
        self.assertEqual(sorted(result),[0,1])
        self.assertEqual(self.s.head()[1][0],1)

    def test_concurrent_same_id(self):
        with ThreadPoolExecutor(2) as p:
            results=list(p.map(lambda _: first(opened(self.path)), range(2)))
        self.assertEqual(results[0],results[1])
        self.assertEqual(self.s.head()[1][0],1)

    def test_budget_boundary(self):
        # Small injected limit exercises the same boundary without a quadratic 128-season run.
        with patch("src.civilization_store_candidate.LIMIT",2):
            r=first(self.s)
            self.s.submit("s2",1,(),(),CEILINGS)
            before=self.s.head()
            with self.assertRaisesRegex(ValueError,"budget"): self.s.submit("s3",2,(),(),CEILINGS)
            self.assertEqual(first(self.s),r)
            self.assertEqual(self.s.head(),before)

    def test_sql_abort_rolls_back(self):
        before=self.s.head()
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db:
            db.execute("CREATE TRIGGER fail BEFORE UPDATE ON head BEGIN SELECT RAISE(ABORT,'forced failure'); END")
        with self.assertRaises(sqlite3.IntegrityError): first(self.s)
        self.assertEqual(opened(self.path).head(),before)
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db: db.execute('DROP TRIGGER fail')
        self.assertEqual(first(self.s)[0],1)

    def test_process_exit_before_commit_and_after_commit(self):
        before=self.s.head()
        code="from test_m0r_civilization_store import opened,first; import os,sys; s=opened(sys.argv[1]); "
        dead=subprocess.run([sys.executable,'-c',code+'s._advance_head=lambda *a: os._exit(71); first(s)',str(self.path)])
        self.assertEqual(dead.returncode,71)
        self.assertEqual(opened(self.path).head(),before)
        done=subprocess.run([sys.executable,'-c',code+'first(s); os._exit(72)',str(self.path)])
        self.assertEqual(done.returncode,72)
        s=opened(self.path); after=s.head()
        self.assertEqual(after[1][0],1)
        self.assertEqual(first(s)[0],1)
        self.assertEqual(s.head(),after)

    def test_tamper_and_wrong_context(self):
        first(self.s)
        for query in ("UPDATE journal SET command='{}'", "UPDATE journal SET receipt='{}'", "UPDATE head SET tag='bad'", "DELETE FROM journal"):
            p=self.path.with_name('bad.db'); shutil.copyfile(self.path,p)
            with closing(sqlite3.connect(p, isolation_level=None)) as db: db.execute(query)
            with self.assertRaises(ValueError): opened(p)
        for world,key,g in [('other',KEY,initial()),('test-world',b'x'*32,initial()),('test-world',KEY,genesis(fixture(),()))]:
            with self.assertRaises(ValueError): Store(self.path,world,key,g)

    def test_rollback_pin_and_create(self):
        backup=self.path.with_name('old.db'); shutil.copyfile(self.path,backup)
        first(self.s); pin=self.s.head()[1]
        self.assertEqual(self.s.head(pin=pin)[1],pin)
        rolled=opened(backup)
        self.assertEqual(rolled.head()[1][0],0)
        with self.assertRaisesRegex(ValueError,'pin'): rolled.head(pin=pin)
        with self.assertRaises(FileExistsError): opened(self.path,True)
        with self.assertRaises(sqlite3.OperationalError): opened(self.path.with_name('missing.db'))
        self.assertFalse(self.path.with_name('missing.db').exists())
