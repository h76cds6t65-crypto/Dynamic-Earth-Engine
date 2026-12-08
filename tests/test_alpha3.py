import pathlib, subprocess, sys, tempfile, unittest
from src.m0_v3 import World, Inbox, command, movement, genesis, Rejected, recover_copy, MAX_BATCH, MAX_PENDING
from src.spacetime import MAX_NS

class Scheduler(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=str(pathlib.Path(self.tmp.name)/'w.db'); self.w=World(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def reopen(self): self.w.close(); self.w=World(self.path)
    def op(self,actor,key,op,**args):
        s=self.w.snapshot(); return self.w.execute(actor,command(key,s['version'],op,**args),s['generation'])
    def schedule(self,key,due=10,priority=10,actor='alice',**m):
        return self.op(actor,key,'schedule',event_id=key,due=due,priority=priority,move=movement(**m))['effects'][0]['event_id']
    def advance(self,end,key='advance'): return self.op('coordinator',key,'advance',to=end)
    def crash(self,code,body,*args):
        self.w.close()
        try: p=subprocess.run([sys.executable,'-c','from src.m0_v3 import *; import sys; w=World(sys.argv[1]); '+body,self.path,*args],capture_output=True,timeout=15)
        finally: self.w=World(self.path)
        self.assertEqual(p.returncode,code,p.stderr)
    def test_order_and_exact_ledgers(self):
        a=self.schedule('later',due=20); b=self.schedule('first',priority=0,amount=10); c=self.schedule('second',priority=0,kind='grain',amount=5); d=self.schedule('third',priority=1,amount=9)
        r=self.advance(10); self.assertEqual([x['event_id'] for x in r['effects']],[b,c,d]); self.assertEqual([x['tick'] for x in r['effects']],[10]*3)
        self.assertEqual(self.w.snapshot()['stock'],{'water':{'A':69981,'B':30019},'grain':{'A':11995,'B':8005}})
        self.assertEqual(list(self.w.snapshot()['pending']),[a]); self.reopen(); self.advance(20,'next'); self.assertEqual(self.w.verify()['stock']['water']['A'],69980)
    def test_empty_advance(self):
        self.advance(MAX_NS); self.assertEqual(self.w.verify()['tick'],MAX_NS)
        with self.assertRaises(Rejected): self.advance(MAX_NS,'repeat')
    def test_wrong_owner_unit_frame(self):
        for k,x in [('owner','AST'),('unit','kg'),('frame','unknown'),('amount',True),('amount',-1),('kind','unknown')]:
            with self.subTest(k=k), self.assertRaises(Rejected): self.op('alice',k,'schedule',event_id=k,due=10,priority=1,move=movement()|{k:x})
        self.assertEqual(self.w.verify(),genesis())
    def test_authority_at_execution(self):
        self.schedule('water'); self.schedule('grain',kind='grain'); self.op('admin','revoke','permission',subject='alice',kind='water',allow=False)
        r=self.advance(10); self.assertEqual([e['status'] for e in r['effects']],['FAILED','APPLIED']); self.assertEqual(r['effects'][0]['reason'],'authorization'); self.assertEqual(self.w.verify()['stock']['water'],genesis()['stock']['water'])
        with self.assertRaises(Rejected): self.schedule('again',due=11)
        self.op('admin','grant','permission',subject='alice',kind='water',allow=True); self.schedule('again',due=11); self.advance(11,'next')
    def test_insufficient_future_stock(self):
        self.schedule('first',amount=70000); self.schedule('second',amount=1); r=self.advance(10); self.assertEqual([e['status'] for e in r['effects']],['APPLIED','FAILED']); self.assertEqual(r['effects'][1]['reason'],'insufficient stock'); self.assertEqual(self.w.verify()['stock']['water'],{'A':0,'B':100000})
    def test_cancel_and_reused_label(self):
        eid=self.schedule('one');
        with self.assertRaises(Rejected): self.op('bob','steal','cancel',event_id=eid)
        self.op('alice','cancel','cancel',event_id=eid)
        r=self.op('alice','new','schedule',event_id='one',due=10,priority=10,move=movement()); self.assertNotEqual(r['effects'][0]['event_id'],eid)
        self.assertEqual(len(self.advance(10)['effects']),1)
    def test_bad_time_and_noncoordinator(self):
        for due in [0,-1,True,MAX_NS+1]:
            with self.subTest(due=due),self.assertRaises(Rejected): self.schedule('bad',due=due)
        with self.assertRaises(Rejected): self.op('alice','bad','advance',to=1)
        with self.assertRaises(Rejected): self.schedule('bad',actor='bob')
        self.assertEqual(self.w.verify(),genesis())
    def test_idempotency_and_lease(self):
        p=command('same',0,'schedule',event_id='x',due=10,priority=0,move=movement()); r=self.w.execute('alice',p,1); self.assertEqual(self.w.execute('alice',p,1),r)
        with self.assertRaises(Rejected): self.w.execute('alice',p|{'args':p['args']|{'priority':1}},1)
        self.op('admin','rotate','rotate'); self.reopen()
        with self.assertRaises(Rejected): self.w.execute('alice',p,1)
        self.assertEqual(self.w.execute('alice',p,2),r)
        with self.assertRaises(Rejected): self.w.execute('alice',command('stale',1,'schedule',event_id='x',due=11,priority=0,move=movement()),2)
    def test_batch_limit_atomic(self):
        for i in range(MAX_BATCH+1): self.schedule(str(i),due=i+1)
        prior=self.w.snapshot()
        with self.assertRaises(Rejected): self.advance(MAX_BATCH+1)
        self.assertEqual(self.w.verify(),prior); self.advance(MAX_BATCH,'partial'); self.advance(MAX_BATCH+1,'finish'); self.assertFalse(self.w.verify()['pending'])
    def test_pending_limit(self):
        for i in range(MAX_PENDING): self.schedule(str(i),due=i+1)
        with self.assertRaises(Rejected): self.schedule('excess',due=999)
        self.assertEqual(len(self.w.verify()['pending']),MAX_PENDING)
    def test_crash_before_advance(self):
        self.schedule('a'); self.schedule('b',kind='grain'); prior=self.w.snapshot()
        self.crash(81,"w.execute('coordinator',command('advance',2,'advance',to=10),1,_crash='before')")
        self.assertEqual(self.w.verify(),prior); self.advance(10); self.assertEqual(self.w.verify()['version'],3)
    def test_crash_after_advance(self):
        self.schedule('a'); self.schedule('b',kind='grain'); self.crash(82,"w.execute('coordinator',command('advance',2,'advance',to=10),1,_crash='after')")
        before=self.w.verify(); self.assertEqual(before['version'],3); self.assertEqual(len(self.w.execute('coordinator',command('advance',2,'advance',to=10),1)['effects']),2); self.assertEqual(self.w.verify(),before)
    def test_delivery_retry(self):
        self.schedule('a'); self.advance(10); ip=str(pathlib.Path(self.tmp.name)/'i.db'); self.crash(83,'w.deliver(Inbox(sys.argv[2]),_crash=True)',ip)
        i=Inbox(ip)
        try:
            self.assertEqual(i.count(),1); self.assertEqual(self.w.deliver(i),2); self.assertEqual(i.count(),2); self.assertEqual(self.w.deliver(i),0)
        finally: i.close()
    def test_projection_read_only(self):
        self.advance(10); prior=self.w.verify(); t,p,v=self.w.project('local-static','root',(10,0,0),(2,0,0)); self.assertEqual((t,p,v),(10,(10**29+10,0,0),(2,0,0))); self.assertEqual(self.w.project('root','local-static',p,v),(10,(10,0,0),(2,0,0))); self.assertEqual(self.w.verify(),prior)
    def test_corrupt_journal_rejected(self):
        self.schedule('a'); self.w.db.execute("UPDATE journal3 SET chain='bad'")
        with self.assertRaises(Rejected): self.w.verify()
        dest=pathlib.Path(self.tmp.name)/'recover.db'
        with self.assertRaises(Rejected): recover_copy(self.path,dest)
        self.assertFalse(dest.exists())
    def test_corrupt_outbox_rejected(self):
        self.schedule('a'); self.w.db.execute('DELETE FROM outbox3')
        with self.assertRaises(Rejected): self.w.verify()
    def test_recovery_preserves_pending_and_source(self):
        self.schedule('a'); self.schedule('b',due=20); self.advance(10); prior=self.w.verify(); self.w.db.execute("UPDATE state3 SET state='{}'"); original=pathlib.Path(self.path).read_bytes(); dest=pathlib.Path(self.tmp.name)/'recover.db'; self.assertEqual(recover_copy(self.path,dest),prior); self.assertEqual(pathlib.Path(self.path).read_bytes(),original)
        w=World(dest)
        try: self.assertEqual(w.verify(),prior); w.execute('coordinator',command('next',3,'advance',to=20),1); self.assertFalse(w.verify()['pending'])
        finally: w.close()
        with self.assertRaises(FileExistsError): recover_copy(self.path,dest)
    def test_schema2_refused(self):
        from src.m0_v2 import World as Old
        p=str(pathlib.Path(self.tmp.name)/'old.db'); old=Old(p); old.close(); before=pathlib.Path(p).read_bytes()
        with self.assertRaises(Rejected): World(p)
        self.assertEqual(pathlib.Path(p).read_bytes(),before)
    def test_checkpoint_pending_and_reopen(self):
        self.w.checkpoint(); self.schedule('a'); h=self.w.checkpoint(); self.assertEqual(self.w.checkpoint(),h); self.reopen(); self.advance(10); self.w.checkpoint(); self.assertFalse(self.w.verify()['pending'])
    def test_checkpoint_corruption_blocks_recovery(self):
        self.schedule('a'); self.w.checkpoint(); self.w.db.execute("UPDATE checkpoint3 SET hash='bad'")
        with self.assertRaises(Rejected): self.w.verify()
        dest=pathlib.Path(self.tmp.name)/'recover.db'
        with self.assertRaises(Rejected): recover_copy(self.path,dest)
        self.assertFalse(dest.exists())
    def test_same_tick_budget_no_skip(self):
        ids=[self.schedule(str(i),due=10) for i in range(MAX_BATCH+1)]
        prior=self.w.verify()
        with self.assertRaises(Rejected): self.advance(10)
        self.assertEqual(self.w.verify(),prior); self.op('alice','cancel','cancel',event_id=ids[-1]); self.assertEqual(len(self.advance(10)['effects']),MAX_BATCH)
    def test_two_connections_stale_version(self):
        other=World(self.path)
        try:
            self.schedule('a'); p=command('b',0,'schedule',event_id='b',due=11,priority=0,move=movement())
            with self.assertRaises(Rejected): other.execute('alice',p,1)
            self.assertEqual(other.verify(),self.w.verify())
        finally:other.close()
    def test_deterministic_replay_independent_fixture(self):
        other=World(str(pathlib.Path(self.tmp.name)/'independent.db'))
        try:
            cmds=[('alice',command('a',0,'schedule',event_id='a',due=10,priority=1,move=movement())),('alice',command('b',1,'schedule',event_id='b',due=10,priority=0,move=movement(kind='grain'))),('coordinator',command('go',2,'advance',to=10))]
            for actor,p in cmds:self.assertEqual(self.w.execute(actor,p,1),other.execute(actor,p,1))
            self.assertEqual(self.w.verify(),other.verify()); self.assertEqual(self.w.checkpoint(),other.checkpoint())
        finally:other.close()
