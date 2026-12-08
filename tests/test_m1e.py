import unittest,tempfile,pathlib,subprocess,sys
from copy import deepcopy
from src import adaptive as a, sediment as b
from src.m0 import Rejected
from src.m0_v9 import World, command, movement, recover_copy
from src.m0_v8 import World as OldWorld

def flood(level=0):
    x=a.genesis(); a.change(x,0,5000); a.change(x,0,level); return x

class Adaptive(unittest.TestCase):
    def test_refinement(self):
        x=flood(); r=a.step(x,0,a.NS); self.assertGreater(r['rejected'],0); self.assertEqual(r['accepted'][0]['start'],0); self.assertEqual(r['accepted'][-1]['end'],a.NS)
        for i,z in enumerate(r['accepted']):
            self.assertTrue(a.acceptable(z['indicator'])); self.assertEqual(len(z['substeps']),2)
            if i:self.assertEqual(z['start'],r['accepted'][i-1]['end'])
        a.verify(x,a.NS)
    def test_reuse_equivalent(self):
        for level in (0,999,5000):
            x=flood(level); y=deepcopy(x); self.assertEqual(a.step(x,0,a.NS),a.step(y,0,a.NS,_reuse=False)); self.assertEqual(x,y)
    def test_stationary_ocean(self):
        x=flood(5000); r=a.step(x,0,a.NS); self.assertEqual(r['trials'],1); self.assertEqual(x['sediment_out_ng'],0)
    def test_fail_closed_too_small(self):
        x=flood(); y=deepcopy(x)
        with self.assertRaisesRegex(Rejected,'minimum interval'):a.step(x,0,1)
        self.assertEqual(x,y)
    def test_policy_tamper(self):
        x=flood(); x['integration_policy']['water_ng']+=1
        with self.assertRaisesRegex(Rejected,'policy'):a.verify(x,0)
    def test_coast(self):
        x=flood(999); a.step(x,0,a.NS); self.assertIn('r1c1',x['sea']); a.verify(x,a.NS)
    def test_reference(self):
        x=flood(); coarse=deepcopy(x); ref=deepcopy(x)
        for i in range(5):
            a.step(x,i*a.NS,(i+1)*a.NS); b.step(coarse,i*a.NS,(i+1)*a.NS)
        dt=a.NS//16
        for i in range(80):b.step(ref,i*dt,(i+1)*dt)
        self.assertLess(abs(x['sediment_out_ng']-ref['sediment_out_ng']),abs(coarse['sediment_out_ng']-ref['sediment_out_ng']))
        def e(y):return max(abs(y['elevation_mm'][k]-ref['elevation_mm'][k]) for k in ref['elevation_mm'])
        self.assertLessEqual(e(x),e(coarse))

class WorldTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'world.db'; self.w=World(self.path)
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def op(self,op,actor='coordinator',**args):
        x=self.w.snapshot(); return self.w.execute(actor,command(str(x['version']),x['version'],op,**args),x['generation'])
    def flood(self):self.op('sea_level',level_mm=5000);self.op('sea_level',level_mm=0)
    def test_commit_replay(self):
        self.flood(); r=self.op('step',to=a.NS); self.assertGreater(r['effects'][0]['trials'],1); self.assertEqual(self.w.verify()['tick'],a.NS); h=self.w.checkpoint(); self.w.close();self.w=World(self.path);self.assertEqual(self.w.checkpoint(),h)
    def test_event_split(self):
        self.op('schedule',actor='alice',event_id='e',due=a.NS//2,priority=0,move=movement()); x=self.w.verify()
        with self.assertRaisesRegex(Rejected,'split at event'):self.op('step',to=a.NS)
        self.assertEqual(self.w.verify(),x); self.op('step',to=a.NS//2);self.assertEqual(self.w.verify()['stock']['water']['A'],69999)
    def test_atomic_fail(self):
        self.flood(); x=self.w.verify()
        with self.assertRaisesRegex(Rejected,'minimum interval'):self.op('step',to=1)
        self.assertEqual(self.w.verify(),x)
    def test_crash(self):
        self.flood(); old=self.w.verify();self.w.close(); script="from src.m0_v9 import World,command; import sys; w=World(sys.argv[1]); w.execute('coordinator',command('x',2,'step',to=10**9),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            p=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True);self.assertEqual(p.returncode,code,p.stderr);self.w=World(self.path)
            if phase=='before':self.assertEqual(self.w.verify(),old);self.w.close()
        x=self.w.verify();self.assertEqual(x['tick'],a.NS);self.w.execute('coordinator',command('x',2,'step',to=a.NS),1);self.assertEqual(self.w.verify(),x)
    def test_recover(self):
        self.flood();self.op('step',to=a.NS);x=self.w.verify(); h=self.w.checkpoint();self.w.db.execute("UPDATE state9 SET state='{}'"); p=pathlib.Path(self.tmp.name)/'recover.db';self.assertEqual(recover_copy(self.path,p),x);w=World(p)
        try:self.assertEqual(w.checkpoint(),h)
        finally:w.close()
    def test_old_schema(self):
        p=pathlib.Path(self.tmp.name)/'old.db';OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
