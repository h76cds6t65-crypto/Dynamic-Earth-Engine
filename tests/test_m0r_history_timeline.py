import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as rt, history_timeline as ht, core_recovery_audit as audit
from src.m0 import Rejected
from tools.experiment_m0r37_timeline import fixture,render
from xml.etree import ElementTree as ET

class HistoryTimeline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.w=rt.World(Path(self.tmp.name)/'test.db',profile='natural');self.addCleanup(self.w.close)
        s=self.w.snapshot();self.w.execute('coordinator',rt.command('sea',0,'sea_level',profile='natural',level_mm=2500),s['generation']);self.w.checkpoint()
        s=self.w.snapshot();self.w.execute('coordinator',rt.command('step',1,'step',profile='natural',to=250000000),s['generation'])
    def test_same_tick_and_gap(self):
        t=ht.Timeline(self.w);self.assertEqual(t.count,3);self.assertEqual(t.version_at(0),1);self.assertEqual(t.version_at(249999999),1);self.assertEqual(t.version_at(250000000),2)
        self.assertNotEqual(t.snapshot(0),t.snapshot(1));self.assertEqual(t.at(0),t.view(1));self.assertIsNone(t.receipt(0))
    def test_range_and_types(self):
        t=ht.Timeline(self.w)
        for x in [-1,250000001,True,1.0,'0',None]:
            with self.subTest(x=x),self.assertRaises(Rejected):t.version_at(x)
        for x in [-1,3,True,1.0,'0',None]:
            with self.subTest(x=x),self.assertRaises(Rejected):t.snapshot(x)
    def test_detached_readonly(self):
        fp=audit.fingerprints(self.w);t=ht.Timeline(self.w);s=t.snapshot(1);s['tick']=9;r=t.receipt(1);r['tick']=9;v=t.view(1);v['cells'].clear();i=t.index();i.clear()
        self.assertEqual(t.snapshot(1)['tick'],0);self.assertEqual(t.receipt(1)['tick'],0);self.assertEqual(len(t.view(1)['cells']),100);self.assertEqual(len(t.index()),3);self.assertEqual(fp,audit.fingerprints(self.w));self.assertFalse(self.w.db.in_transaction)
    def test_bad_journal(self):
        self.w.db.execute("UPDATE journal19 SET chain='invalid' WHERE version=1")
        with self.assertRaises(Rejected):ht.Timeline(self.w)
        self.assertFalse(self.w.db.in_transaction)
    def test_bad_outbox(self):
        self.w.db.execute("UPDATE outbox19 SET receipt='{}' WHERE version=1")
        with self.assertRaises(Rejected):ht.Timeline(self.w)
    def test_bad_checkpoint(self):
        self.w.db.execute("UPDATE checkpoint19 SET hash='invalid' WHERE version=1")
        with self.assertRaises(Rejected):ht.Timeline(self.w)
    def test_budget_and_active_transaction(self):
        with patch.object(ht,'MAX_COMMANDS',1),self.assertRaises(Rejected):ht.Timeline(self.w)
        self.w.db.execute('BEGIN')
        try:
            with self.assertRaises(Rejected):ht.Timeline(self.w)
            self.assertTrue(self.w.db.in_transaction)
        finally:self.w.db.rollback()
    def test_full_fixture(self):
        a,av,af=fixture(Path(self.tmp.name)/'a.db');b,bv,bf=fixture(Path(self.tmp.name)/'b.db',True)
        self.assertEqual(a.index(),b.index());self.assertEqual(av,bv);self.assertEqual(af,bf);self.assertEqual(a.version_at(1000000000),6);self.assertEqual(a.version_at(999999999),4);self.assertEqual(a.count,15)
        svg=render([av[i] for i in (0,1,5,6)]);ET.fromstring(svg);self.assertIn('v5 | 1 s',svg);self.assertIn('v6 | 1 s',svg)
