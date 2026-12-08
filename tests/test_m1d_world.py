import pathlib, tempfile, unittest, subprocess, sys
from src import sediment as s
from src.m0 import Rejected
from src.m0_v8 import World, command, movement, recover_copy
from src.m0_v7 import World as OldWorld
class MorphWorld(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'world.db'; self.w=World(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def op(self,op,actor='coordinator',**args):
        a=self.w.snapshot(); return self.w.execute(actor,command(str(a['version']),a['version'],op,**args),a['generation'])
    def sea(self,h): return self.op('sea_level',level_mm=h)['effects'][0]
    def step(self,dt=s.NS): return self.op('step',to=self.w.snapshot()['tick']+dt)['effects'][0]
    def state(self): return self.w.verify()['natural']
    def balance(self):
        a=self.state(); self.assertEqual(sum(a['water_ng'].values()),a['initial_ng']+a['rain_in_ng']+a['sea_in_ng']-a['runoff_out_ng']-a['sea_out_ng']); self.assertEqual(sum(a['bed_solid_ng'].values())+sum(a['suspended_ng'].values())+a['sediment_out_ng'],a['initial_solid_ng'])
    def flood(self,level=0): self.sea(5000); self.sea(level)
    def test_initial(self):
        a=self.state(); self.assertEqual(a['initial_solid_ng'],20000*10**12); self.assertEqual(a['elevation_mm'],a['config']['elevation']); self.balance()
    def test_retreat_retains_basin(self):
        self.sea(2000); self.sea(0); a=self.state(); self.assertNotIn('r2c2',a['sea']); self.assertEqual(a['water_ng']['r2c2'],3000*s.MASS_PER_MM); self.balance()
    def test_erosion_and_deposition(self):
        self.flood(); results=[self.step() for _ in range(5)]; a=self.state(); self.assertTrue(any(r['bed_delta_mm'] for r in results)); self.assertGreater(sum(sum(r['eroded_ng'].values()) for r in results),0); self.assertGreater(sum(sum(r['deposited_ng'].values()) for r in results),0); self.assertGreater(a['sediment_out_ng'],0); self.balance()
    def test_fixed_sea_level_coast_change(self):
        self.flood(999); a=self.state(); self.assertNotIn('r1c1',a['sea']); r=self.step(); b=self.state(); self.assertEqual(a['sea_level_mm'],b['sea_level_mm']); self.assertIn('r1c1',r['coast_reconciliation']['inundated']); self.assertLess(b['elevation_mm']['r1c1'],a['elevation_mm']['r1c1']); self.assertGreater(r['coast_reconciliation']['sediment_out_ng'],0); self.balance()
    def test_reclassification_exports_suspended(self):
        self.flood(); self.step(); a=self.state(); self.assertGreater(sum(a['suspended_ng'].values()),0); r=self.sea(5000); b=self.state(); self.assertEqual(sum(b['suspended_ng'].values()),0); self.assertEqual(r['sediment_out_ng'],sum(a['suspended_ng'].values())); self.balance()
    def test_all_ocean_stationary(self):
        self.sea(5000); a=self.state(); r=self.step(); b=self.state(); self.assertEqual(a['bed_solid_ng'],b['bed_solid_ng']); self.assertEqual(sum(r['eroded_ng'].values()),0); self.assertEqual(r['rain_ng'],0); self.balance()
    def test_no_bypass(self):
        with self.assertRaisesRegex(Rejected,'requires step'):self.op('advance',to=s.NS)
        with self.assertRaises(Rejected):self.step(s.NS+1)
        with self.assertRaises(Rejected):self.op('sea_level',actor='alice',level_mm=1)
        self.assertEqual(self.state()['solver_tick'],0)
    def test_event_boundary(self):
        self.op('schedule',actor='alice',event_id='e',due=s.NS//2,priority=0,move=movement()); self.flood()
        with self.assertRaisesRegex(Rejected,'split at event'):self.step()
        self.step(s.NS//2); self.assertEqual(self.w.verify()['stock']['water']['A'],69999); self.balance()
    def test_atomic_late_failure(self):
        from src.coupling import proposal, flow, read, write
        self.flood(999); a=self.w.verify(); p=proposal('invalid','HYD',[read('water','A',70001),read('water','B',30000)],[write('water','A'),write('water','B')],flow('water','HYD','g','local-static','A','B',1))
        with self.assertRaisesRegex(Rejected,'staged read'):self.op('step',to=s.NS,proposals=[p])
        self.assertEqual(self.w.verify(),a); self.assertEqual(self.w.db.execute('SELECT COUNT(*) FROM journal8').fetchone()[0],a['version'])
    def test_crash_and_retry(self):
        self.flood(999); a=self.w.snapshot(); self.w.close(); script="from src.m0_v8 import World,command; import sys; w=World(sys.argv[1]); w.execute('coordinator',command('x',2,'step',to=10**9),1,_crash=sys.argv[2])"
        for phase,code,t in [('before',81,0),('after',82,s.NS)]:
            p=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True); self.assertEqual(p.returncode,code,p.stderr); self.w=World(self.path); self.assertEqual(self.state()['solver_tick'],t); self.balance()
            if phase=='before':self.assertEqual(self.w.verify(),a); self.w.close()
        b=self.w.verify(); self.w.execute('coordinator',command('x',2,'step',to=s.NS),1); self.assertEqual(self.w.verify(),b)
    def test_recovery_and_checkpoint(self):
        self.flood(999); self.step(); a=self.w.verify(); h=self.w.checkpoint(); self.w.db.execute("UPDATE state8 SET state='{}'"); p=pathlib.Path(self.tmp.name)/'copy.db'; self.assertEqual(recover_copy(self.path,p),a); w=World(p)
        try:self.assertEqual(w.checkpoint(),h)
        finally:w.close()
    def test_old_schema(self):
        p=pathlib.Path(self.tmp.name)/'old.db'; OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
    def test_tamper_bed(self):
        a=self.state(); a['elevation_mm']['r1c1']-=1
        with self.assertRaisesRegex(Rejected,'bed mass/height'):s.verify(a,0)
    def test_tamper_solid(self):
        a=self.state(); a['bed_solid_ng']['r1c1']+=1
        with self.assertRaisesRegex(Rejected,'solid conservation'):s.verify(a,0)
