import tempfile, unittest, pathlib, json
from src import editor_branch as ed, m0_v19 as rt, m0_v18 as base
from src.m0 import Rejected, digest, canonical

class EditorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.dir=pathlib.Path(self.tmp.name);self.path=self.dir/'parent.db';self.w=rt.World(self.path);self.addCleanup(self.w.close)
    def send(self,op,actor='coordinator',**args):
        s=self.w.snapshot();return self.w.execute(actor,rt.command('p'+str(s['version']),s['version'],op,**args),s['generation'])
    def branch(self,v=0,name='branch.db',parent=None):
        b=ed.fork(parent or self.w,self.dir/name,v);self.addCleanup(b.close);return b
    def p(self,b,key='edit',kind='sea_level',value=500):return ed.intent(b.metadata(),key,b.snapshot()['version'],kind,value)
    def test_parent_unchanged_and_past_fork(self):
        self.send('step',to=250000000);before=self.path.read_bytes();s=self.w.snapshot();b=self.branch();self.assertEqual(b.snapshot()['tick'],0);b.commit(self.p(b));self.assertEqual(self.w.verify(),s);self.assertEqual(self.path.read_bytes(),before)
    def test_nonzero_prefix(self):
        self.send('step',to=250000000);s=self.w.snapshot();self.send('step',to=500000000);b=self.branch(1);self.assertEqual(b.verify(),s);self.assertEqual(b.metadata()['anchor_hash'],digest(s))
    def test_unique_branch_and_foreign_intent(self):
        a=self.branch();b=self.branch(name='b.db');self.assertNotEqual(a.metadata()['branch'],b.metadata()['branch']);with_reject=self.assertRaises(Rejected)
        with with_reject:b.commit(self.p(a))
    def test_no_overwrite_or_alias(self):
        before=self.path.read_bytes()
        with self.assertRaises(FileExistsError):ed.fork(self.w,self.path,0)
        alias=self.dir/'alias';alias.symlink_to(self.path)
        with self.assertRaises(FileExistsError):ed.fork(self.w,alias,0)
        self.assertEqual(self.path.read_bytes(),before)
    def test_preview_and_sources(self):
        b=self.branch();p=self.p(b);before=b.snapshot();r=b.preview(p);self.assertEqual(b.snapshot(),before);self.assertEqual(b.commit(p),r);after=b.verify();q=r['source_sink'];self.assertGreater(q['water_in_ng'],0);self.assertEqual(sum(after['natural']['water_ng'].values())-sum(before['natural']['water_ng'].values()),q['water_in_ng']-q['water_out_ng']);self.assertEqual(r['provenance'],'EDITOR_INTERVENTION')
        r=b.commit(self.p(b,'down',value=0));self.assertGreater(r['source_sink']['water_out_ng'],0)
    def test_duplicate_and_conflict(self):
        b=self.branch();p=self.p(b);r=b.commit(p);self.assertEqual(b.commit(p),r)
        with self.assertRaises(Rejected):b.commit(dict(p,value=100))
        self.assertEqual(b.verify()['version'],1)
    def test_stale_invalid_and_ordinary_operations(self):
        b=self.branch();p=self.p(b);b.commit(p);s=b.snapshot()
        for x in [dict(p,key='new'),self.p(b,'bad',value=5001),self.p(b,'bad',value=True),self.p(b,'bad','birth',1),self.p(b,'bad','step',0)]:
            with self.subTest(x=x),self.assertRaises(Rejected):b.commit(x)
        self.assertEqual(b.verify(),s)
    def test_reopen_and_tampering(self):
        b=self.branch();b.commit(self.p(b));s=b.verify();c=ed.Branch(self.dir/'branch.db');self.addCleanup(c.close);self.assertEqual(c.verify(),s);c.db.execute("UPDATE edits SET receipt='{}'")
        with self.assertRaises(Rejected):c.verify()
    def test_parent_prefix_tampering(self):
        self.send('step',to=250000000);b=self.branch(1);b.db.execute("UPDATE branch SET prefix='[]'")
        with self.assertRaises(Rejected):b.verify()
    def test_no_schema_cross_open(self):
        b=self.branch()
        with self.assertRaises(Rejected):rt.World(self.dir/'branch.db')
        with self.assertRaises(Rejected):ed.Branch(self.path)
    def test_pending_inherited_and_no_skip(self):
        self.send('schedule',actor='alice',event_id='mid',due=125000000,priority=1,move=base.movement());b=self.branch(1)
        with self.assertRaises(Rejected):b.commit(self.p(b,'skip','step',250000000))
        b.commit(self.p(b,'step','step',125000000));self.assertEqual(b.verify()['stock']['water'],{'A':69999,'B':30001});self.assertIn('1:mid',self.w.verify()['pending'])
    def test_natural_profile(self):
        n=rt.World(self.dir/'natural.db',profile='natural');self.addCleanup(n.close);b=self.branch(parent=n);b.commit(self.p(b));b.commit(self.p(b,'step','step',250000000));s=b.verify();self.assertIsNone(s['civil']);self.assertEqual(s['delegations'],{})
    def test_preview_many_equivalence(self):
        b=self.branch();b.commit(self.p(b));ps=[self.p(b,str(i),value=i*50) for i in range(8)];s=b.snapshot();self.assertEqual(b.preview_many(ps),[b.preview(p) for p in ps]);self.assertEqual(b.verify(),s)
        with self.assertRaises(Rejected):b.preview_many(ps*3)
    def test_bounds(self):
        with self.assertRaises(Rejected):ed.fork(self.w,self.dir/'bad.db',257)
        with self.assertRaises(Rejected):ed.fork(self.w,self.dir/'bad.db',1)
