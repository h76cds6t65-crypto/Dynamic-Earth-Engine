import pathlib, subprocess, sys, tempfile, unittest
from fractions import Fraction as F
from src.m0_v2 import World, Inbox, intent, Rejected, GENESIS
from src.m0 import World as OldWorld
from src.spacetime import Frames, Frame, MAX_NS, decode_tick

DEEP=13_800_000_000*31_557_600*10**9
class TimeFrame(unittest.TestCase):
    def test_tick_encoding(self):
        self.assertEqual(decode_tick(str(MAX_NS)),MAX_NS)
        for a in ('00','-1','1.1','１',str(MAX_NS+1),1):
            with self.subTest(a=a),self.assertRaises(ValueError): decode_tick(a)
    def test_local_displacement_and_rotation(self):
        fs=Frames(DEEP,{'root':Frame(None),'galaxy':Frame('root',(10**29,0,0)), 'room':Frame('galaxy',(10**15,0,0),(1,2,3),((0,-1,0),(1,0,0),(0,0,1)),(0,0,F(1,2))), 'desk':Frame('room',(100,0,0))})
        p,v=fs.transform('room','root',(10,0,0),(2,0,0),DEEP)
        self.assertEqual(p,(10**29+10**15,10,0)); self.assertEqual(v,(-4,4,3))
        self.assertEqual(fs.transform('root','room',p,v,DEEP),((10,0,0),(2,0,0)))
        self.assertEqual(fs.transform('desk','room',(10,0,0),(0,0,0),DEEP)[0],(110,0,0))
        self.assertEqual(fs.transform('room','room',(10,0,0),(2,0,0),DEEP),((10,0,0),(2,0,0)))
        with self.assertRaises(ValueError): fs.transform('room','root',(0,0,0),(0,0,0),DEEP+1)
        with self.assertRaises(ValueError): fs.transform(None,'root',(0,0,0),(0,0,0),DEEP)
    def test_invalid_frames(self):
        for f in ({'root':Frame(None),'x':Frame('x')},{'root':Frame(None),'x':Frame('unknown')},{'root':Frame(None),'x':Frame('root',rotation=((-1,0,0),(0,1,0),(0,0,1)))},{'root':Frame(None),'x':Frame('root',(0.1,0,0))}):
            with self.subTest(f=f),self.assertRaises(ValueError): Frames(0,f)

class Ledger2(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=str(pathlib.Path(self.tmp.name)/'w.db'); self.ipath=str(pathlib.Path(self.tmp.name)/'i.db'); self.w=World(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def reopen(self): self.w.close(); self.w=World(self.path)
    def crash(self,body,code):
        self.w.close()
        try:
            p=subprocess.run([sys.executable,'-c','from src.m0_v2 import World,Inbox,intent; import sys; w=World(sys.argv[1]); '+body,self.path,self.ipath],capture_output=True,timeout=10)
        finally: self.w=World(self.path)
        self.assertEqual(p.returncode,code,p.stderr)
    def test_deep_time(self):
        self.w.transfer('alice',intent(tick=DEEP),1)
        self.w.transfer('alice',intent('t2',expected_version=1,tick=DEEP+10**6),1); self.reopen()
        self.assertEqual(self.w.verify()['tick'],DEEP+10**6)
    def test_clock_limits(self):
        for value in (-1,True,1.0,MAX_NS+1,0):
            with self.subTest(value=value),self.assertRaises(Rejected): self.w.transfer('alice',intent(tick=value),1)
        self.assertEqual(self.w.snapshot()['version'],0)
        self.w.transfer('alice',intent(tick=MAX_NS),1)
        with self.assertRaises(Rejected): self.w.transfer('alice',intent('next',tick=MAX_NS,expected_version=1),1)
        self.reopen(); self.assertEqual(self.w.snapshot()['tick'],MAX_NS)
    def test_lease_fencing(self):
        p=intent(); r=self.w.transfer('alice',p,1); self.assertEqual(self.w.rotate_lease(),2); self.reopen()
        for q in (p,intent('t2',expected_version=1,tick=2)):
            with self.assertRaises(Rejected): self.w.transfer('alice',q,1)
        self.assertEqual(self.w.transfer('alice',p,2),r)
        self.w.rotate_lease(); self.w.transfer('alice',intent('t2',expected_version=1,tick=2),3)
        self.reopen(); self.assertEqual(self.w.verify()['version'],2)
    def test_two_connections(self):
        other=World(self.path)
        try:
            self.w.rotate_lease()
            with self.assertRaises(Rejected): other.transfer('alice',intent(),1)
            other.transfer('alice',intent(),2)
            self.assertEqual(self.w.snapshot()['version'],1)
        finally: other.close()
    def test_rejects(self):
        for actor,p,g in [('bob',intent(),1),('alice',intent(amount=70001),1),('alice',intent(amount=True),1),('alice',intent(unit='kg'),1),('alice',intent(),True),('alice',intent(expected_version=1),1)]:
            with self.subTest(actor=actor,p=p,g=g),self.assertRaises(Rejected): self.w.transfer(actor,p,g)
        self.assertEqual(self.w.verify()['stock'],GENESIS)
        self.w.transfer('alice',intent(),1)
        with self.assertRaises(Rejected): self.w.transfer('alice',intent(amount=2),1)
        self.assertEqual(self.w.verify()['version'],1)
    def test_checkpoint(self):
        h=self.w.checkpoint(); self.assertEqual(h,self.w.checkpoint()); self.w.transfer('alice',intent(),1); self.w.checkpoint(); self.w.rotate_lease(); self.w.transfer('bob',intent('b',source='B',destination='A',expected_version=1,tick=2),2); self.reopen(); self.assertEqual(self.w.verify()['stock'],GENESIS)
    def test_checkpoint_corruption(self):
        self.w.checkpoint(); self.w.db.execute("UPDATE checkpoints SET hash='bad'")
        with self.assertRaises(Rejected): self.w.verify()
    def test_journal_corruption(self):
        self.w.transfer('alice',intent(),1); self.w.db.execute("UPDATE events SET hash='bad'")
        with self.assertRaises(Rejected): self.w.verify()
    def test_outbox_corruption(self):
        self.w.transfer('alice',intent(),1); self.w.db.execute('DELETE FROM outbox')
        with self.assertRaises(Rejected): self.w.verify()
    def test_crash_before(self):
        self.crash("w.transfer('alice',intent(),1,_crash='before')",71); self.assertEqual(self.w.verify()['version'],0); self.w.transfer('alice',intent(),1); self.assertEqual(self.w.verify()['version'],1)
    def test_crash_after(self):
        self.crash("w.transfer('alice',intent(),1,_crash='after')",72); self.assertEqual(self.w.verify()['version'],1); self.w.transfer('alice',intent(),1); self.assertEqual(self.w.verify()['version'],1)
    def test_delivery_crash(self):
        self.w.transfer('alice',intent(),1); self.crash('w.deliver(Inbox(sys.argv[2]),_crash=True)',73)
        i=Inbox(self.ipath)
        try:
            self.assertEqual(i.count(),1); self.assertEqual(self.w.db.execute('SELECT acked FROM outbox').fetchone()[0],0)
            self.assertEqual(self.w.deliver(i),1); self.assertEqual(self.w.deliver(i),0); self.assertEqual(i.count(),1)
            with self.assertRaises(Rejected): i.accept(1,'different')
        finally: i.close()
        self.reopen(); self.assertEqual(self.w.verify()['version'],1)
    def test_no_implicit_migration(self):
        p=str(pathlib.Path(self.tmp.name)/'old.db'); old=OldWorld(p); old.close()
        with self.assertRaises(Rejected): World(p)
        old=OldWorld(p); self.assertEqual(old.verify()['stock'],GENESIS); old.close()
