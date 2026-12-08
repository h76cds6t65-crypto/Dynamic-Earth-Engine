import pathlib, subprocess, sys, tempfile, unittest
from src import surface as c
from src.m0 import Rejected
from src.m0_v7 import World, command, movement, recover_copy
from src.m0_v6 import World as OldWorld

class SurfaceWorld(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'world.db'; self.w=World(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def op(self,op,actor='coordinator',**args):
        s=self.w.snapshot(); return self.w.execute(actor,command(str(s['version']),s['version'],op,**args),s['generation'])
    def sea(self,h): return self.op('sea_level',level_mm=h)['effects'][0]
    def state(self): return self.w.verify()['natural']
    def balance(self):
        s=self.state(); self.assertEqual(sum(s['water_ng'].values()),s['initial_ng']+s['rain_in_ng']+s['sea_in_ng']-s['runoff_out_ng']-s['sea_out_ng'])
    def test_initial(self):
        s=self.state(); self.assertEqual(len(s['sea']),3); self.assertEqual(s['initial_ng'],3*1000*c.MASS_PER_MM+100*c.NS); self.assertNotIn('r2c2',s['sea']); self.balance()
    def test_sill(self):
        r=self.sea(1000); self.assertIn('r1c1',r['inundated']); self.assertNotIn('r2c2',self.state()['sea']); self.assertEqual(self.state()['water_ng']['r1c1'],0); self.assertEqual(r['sea_out_ng'],100*c.NS); self.balance()
    def test_inundation(self):
        self.sea(2000); s=self.state(); self.assertIn('r2c2',s['sea']); self.assertEqual(s['water_ng']['r2c2'],3000*c.MASS_PER_MM); self.balance()
    def test_retreat_traps_water(self):
        self.sea(2000); r=self.sea(0); s=self.state(); self.assertIn('r2c2',r['disconnected']); self.assertEqual(s['water_ng']['r2c2'],3000*c.MASS_PER_MM); self.assertNotIn('r2c2',s['sea']); self.balance()
    def test_no_change(self):
        self.sea(2000); before=self.state(); r=self.sea(2000); self.assertEqual(self.state(),before); self.assertEqual(r['adjustments'],[])
    def test_reject(self):
        before=self.w.verify()
        for value in (5001,-2001,True,1.5):
            with self.assertRaises(Rejected):self.sea(value)
        with self.assertRaises(Rejected):self.op('sea_level',actor='alice',level_mm=0)
        self.assertEqual(self.w.verify(),before)
    def test_rain(self):
        self.sea(2000); s=self.state(); self.op('step',to=c.NS); self.assertEqual(self.state()['rain_in_ng'],10*c.NS*(25-len(s['sea']))); self.balance()
    def test_replay_retry(self):
        p=command('rise',0,'sea_level',level_mm=2000); r=self.w.execute('coordinator',p,1); self.assertEqual(self.w.execute('coordinator',p,1),r); h=self.w.checkpoint(); self.w.close(); self.w=World(self.path); self.assertEqual(self.w.checkpoint(),h); self.balance()
    def test_crash(self):
        self.w.close(); script="from src.m0_v7 import World,command; import sys; w=World(sys.argv[1]); w.execute('coordinator',command('rise',0,'sea_level',level_mm=2000),1,_crash=sys.argv[2])"
        for phase,code,level in [('before',81,0),('after',82,2000)]:
            x=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True); self.assertEqual(x.returncode,code,x.stderr); self.w=World(self.path); self.assertEqual(self.state()['sea_level_mm'],level); self.balance()
            if phase=='before': self.w.close()
    def test_event_boundary(self):
        self.op('schedule',actor='alice',event_id='x',due=c.NS//2,priority=0,move=movement()); self.sea(2000)
        with self.assertRaisesRegex(Rejected,'split at event'):self.op('step',to=c.NS)
        self.op('step',to=c.NS//2); self.assertEqual(self.w.verify()['stock']['water']['A'],69999); self.balance()
    def test_old_schema(self):
        p=pathlib.Path(self.tmp.name)/'old.db'; OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'): World(p)
    def test_recovery(self):
        self.sea(2000); self.op('step',to=c.NS); self.sea(0); before=self.w.verify(); self.w.checkpoint(); self.w.db.execute("UPDATE state7 SET state='{}'"); p=pathlib.Path(self.tmp.name)/'copy.db'; self.assertEqual(recover_copy(self.path,p),before); w=World(p); self.assertEqual(w.verify(),before); w.close()
    def test_min_max(self):
        self.sea(-2000); self.assertFalse(self.state()['sea']); self.balance(); self.sea(5000); self.assertEqual(len(self.state()['sea']),25); self.balance()
    def test_clock_unchanged_and_no_bypass(self):
        self.sea(2000); self.assertEqual(self.w.verify()['tick'],0); self.assertEqual(self.state()['solver_tick'],0)
        with self.assertRaisesRegex(Rejected,'requires step'): self.op('advance',to=c.NS)
    def test_surface_retreat_drains(self):
        self.sea(5000); self.sea(0); old=self.state(); r=self.op('step',to=c.NS)['effects'][0]; new=self.state()
        self.assertGreater(r['sea_out_ng'],0); self.assertEqual(new['sea_out_ng']-old['sea_out_ng'],r['sea_out_ng']); self.assertGreater(len(r['transfers']),0); self.balance()
    def test_atomic_late_failure(self):
        from src.coupling import proposal, flow, read, write
        p=proposal('invalid','HYD',[read('water','A',70001),read('water','B',30000)],[write('water','A'),write('water','B')],flow('water','HYD','g','local-static','A','B',1))
        before=self.w.verify()
        with self.assertRaisesRegex(Rejected,'staged read'):self.op('step',to=c.NS,proposals=[p])
        self.assertEqual(self.w.verify(),before); self.assertEqual(self.w.db.execute('SELECT COUNT(*) FROM journal7').fetchone()[0],0)
    def test_physics_crash(self):
        self.w.close(); script="from src.m0_v7 import World,command; import sys; w=World(sys.argv[1]); w.execute('coordinator',command('step',0,'step',to=10**9),1,_crash=sys.argv[2])"
        for phase,code,t in [('before',81,0),('after',82,c.NS)]:
            x=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True); self.assertEqual(x.returncode,code,x.stderr); self.w=World(self.path); self.assertEqual(self.state()['solver_tick'],t); self.balance()
            if phase=='before':self.w.close()
        self.assertEqual(self.w.execute('coordinator',command('step',0,'step',to=c.NS),1)['version'],1)
    def test_all_ocean_no_land_rain(self):
        self.sea(5000); old=self.state(); r=self.op('step',to=c.NS)['effects'][0]; self.assertEqual(r['rain_ng'],0); self.assertFalse(r['transfers']); self.assertEqual(self.state()['water_ng'],old['water_ng']); self.balance()
