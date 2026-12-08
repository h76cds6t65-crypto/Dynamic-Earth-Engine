import copy, math, pathlib, subprocess, sys, tempfile, unittest
from src import natural as n
from src.m0 import Rejected, digest, MAX
from src.m0_v5 import World, Inbox, command, movement, recover_copy
from src.coupling import proposal, flow, read, write
NS=n.NS

class NaturalPilot(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'world.db'; self.w=World(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def op(self,key,op,actor='coordinator',**args):
        s=self.w.snapshot(); return self.w.execute(actor,command(key,s['version'],op,**args),s['generation'])
    def step(self,dt=NS,**kw):
        s=self.w.snapshot(); return self.op('step-'+str(s['version']),'step',to=s['tick']+dt,**kw)
    def reject(self,fn,reason):
        before=self.w.verify(); counts=[self.w.db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('journal5','outbox5','checkpoint5')]
        with self.assertRaisesRegex(Rejected,reason):fn()
        self.assertEqual(self.w.verify(),before); self.assertEqual([self.w.db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('journal5','outbox5','checkpoint5')],counts)
    def test_01_connectivity(self):
        f=n.fixture(); self.assertEqual(f['sea'],['r0c0','r0c1','r1c0']); self.assertIn('r2c2',f['routes']); self.assertIsNone(f['routes']['r2c2']); self.assertEqual(len(f['routes']),22)
        e=f['elevation'].copy(); e['r1c1']=0; e['r1c2']=0; self.assertIn('r2c2',n.ocean_mask(e,0))
    def test_02_routes_strict_downhill_and_tie(self):
        f=n.fixture(); self.assertEqual(f['routes']['r1c1'],'r0c1')
        for k,v in f['routes'].items():
            if v is not None:self.assertIn(v,n.neighbors(k)); self.assertLess(f['elevation'][v],f['elevation'][k])
    def test_03_registry_bound(self):
        s=self.w.verify()['natural']; f=s['config']; self.assertEqual(s['config_hash'],digest(f)); self.assertEqual(len(f['registry']),96)
        self.assertEqual(f['registry']['water_ng/r1c1']['owner'],'HYD'); self.assertEqual(f['registry']['water_ng/r1c1']['unit'],'ng'); self.assertFalse(f['registry']['sea_mask/r0c0']['mutable'])
        bad=copy.deepcopy(s); bad['config']['registry']['water_ng/r1c1']['owner']='CIV'; bad['config_hash']=digest(bad['config'])
        with self.assertRaisesRegex(Rejected,'registry/config'):n.verify(bad,0)
    def test_04_no_bypass_or_unauthorized(self):
        self.reject(lambda:self.op('x','advance',to=NS),'requires step'); self.reject(lambda:self.op('x','couple',to=NS,proposals=[]),'requires step'); self.reject(lambda:self.op('x','step',actor='alice',to=NS),'coordinator')
        self.reject(lambda:self.op('x','step',to=NS,physics=False),'fields')
    def test_05_step_cap(self):
        self.reject(lambda:self.step(NS+1),'step bound'); self.reject(lambda:self.step(0),'non-forward'); self.reject(lambda:self.step(-1),'clock')
    def test_06_rain_and_mass_four_seconds(self):
        for _ in range(4):self.step()
        s=self.w.verify(); h=s['natural']; self.assertEqual(s['tick'],4*NS); self.assertEqual(h['solver_tick'],s['tick']); self.assertEqual(h['rain_in_ng'],880*NS); self.assertGreater(h['ocean_out_ng'],0); self.assertGreater(h['water_ng']['r2c2'],0)
        self.assertEqual(sum(h['water_ng'].values()),980*NS-h['ocean_out_ng']); self.assertEqual(s['stock']['water'],{'A':70000,'B':30000})
    def test_07_nanosecond(self):
        r=self.step(1)['effects'][0]; h=self.w.verify()['natural']; self.assertEqual(r['rain_ng'],220); self.assertEqual(h['solver_tick'],1); self.assertGreater(r['rounded_routes'],0); self.assertLess(r['rounding_residue_numerator'],r['rounded_routes']*r['rounding_residue_denominator']); self.assertEqual(sum(h['water_ng'].values())+h['ocean_out_ng'],100*NS+220)
    def test_08_analytic_convergence(self):
        errors=[]
        for dt in (NS,NS//2,NS//4):
            stock=100*NS
            for _ in range(4*NS//dt):stock-=n.runoff(stock,dt)[0]
            errors.append(abs(stock/NS-100*math.exp(-1)))
        self.assertGreater(errors[0],errors[1]); self.assertGreater(errors[1],errors[2]); self.assertLess(errors[2],4)
    def test_09_events_split_and_commit(self):
        self.op('reserve','schedule',actor='alice',event_id='water',due=NS//2,priority=0,move=movement(amount=10),reserve=True)
        self.reject(lambda:self.step(),'split at event'); r=self.step(NS//2); self.assertEqual([x['status'] for x in r['effects']],['APPLIED','APPLIED']); self.assertEqual(self.w.verify()['stock']['water']['A'],69990); self.assertFalse(self.w.verify()['pending'])
    def test_10_rollback_after_natural_stage(self):
        p=proposal('invalid','HYD',[read('water','A',70001),read('water','B',30000)],[write('water','A'),write('water','B')],flow('water','HYD','g','local-static','A','B',1))
        self.reject(lambda:self.step(proposals=[p]),'staged read'); p['reads'][0]['value']=70000; r=self.step(proposals=[p]); self.assertEqual(len(r['effects']),2); self.assertEqual(self.w.verify()['stock']['water']['A'],69999)
    def test_11_idempotent_and_version_lease(self):
        p=command('once',0,'step',to=NS); r=self.w.execute('coordinator',p,1); self.assertEqual(self.w.execute('coordinator',p,1),r)
        self.reject(lambda:self.w.execute('coordinator',dict(p,args={'to':NS//2}),1),'idempotency conflict'); self.reject(lambda:self.w.execute('coordinator',command('new',0,'step',to=2*NS),1),'stale version'); self.op('rotate','rotate',actor='admin'); self.reject(lambda:self.w.execute('coordinator',p,1),'stale lease')
    def test_12_reopen_and_determinism(self):
        for _ in range(4):self.step()
        before=self.w.verify(); h=self.w.checkpoint(); self.w.close(); self.w=World(self.path); self.assertEqual(self.w.verify(),before); self.assertEqual(self.w.checkpoint(),h)
        other=World(pathlib.Path(self.tmp.name)/'other.db')
        try:
            for i in range(4):other.execute('coordinator',command('step-'+str(i),i,'step',to=(i+1)*NS),1)
            self.assertEqual(other.checkpoint(),h)
        finally:other.close()
    def test_13_crash_before_after(self):
        self.w.close()
        script="from src.m0_v5 import World,command; import sys; w=World(sys.argv[1]); w.execute('coordinator',command('crash',0,'step',to=10**9),1,_crash=sys.argv[2])"
        for phase,code,tick in [('before',81,0),('after',82,NS)]:
            result=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True); self.assertEqual(result.returncode,code,result.stderr)
            self.w=World(self.path); self.assertEqual(self.w.verify()['tick'],tick); self.assertEqual(self.w.verify()['natural']['solver_tick'],tick)
            if phase=='before':self.w.close()
        r=self.w.execute('coordinator',command('crash',0,'step',to=NS),1); self.assertEqual(r['tick'],NS); self.assertEqual(self.w.verify()['version'],1)
    def test_14_recovery_and_inbox(self):
        self.step(); h=self.w.checkpoint(); self.step(); before=self.w.verify(); self.w.db.execute("UPDATE state5 SET state='{}'")
        dst=pathlib.Path(self.tmp.name)/'recovered.db'; self.assertEqual(recover_copy(self.path,dst),before)
        with self.assertRaises(FileExistsError):recover_copy(self.path,dst)
        rw=World(dst); inbox=Inbox(pathlib.Path(self.tmp.name)/'inbox.db')
        try:
            self.assertEqual(rw.verify(),before); self.assertEqual(rw.deliver(inbox),2); self.assertEqual(rw.deliver(inbox),0); self.assertEqual(inbox.count(),2)
        finally:rw.close(); inbox.close()
    def test_15_corrupt_journal_rejected(self):
        self.step(); self.w.db.execute("UPDATE journal5 SET chain='bad'"); dst=pathlib.Path(self.tmp.name)/'recovered.db'
        with self.assertRaisesRegex(Rejected,'journal mismatch'):recover_copy(self.path,dst)
        self.assertFalse(dst.exists())
    def test_16_quantity_bounds(self):
        with self.assertRaisesRegex(Rejected,'quantity range'):n.runoff(MAX+1,NS)
        with self.assertRaisesRegex(Rejected,'quantity range'):n.runoff(-1,NS)
        self.assertEqual(n.runoff(0,NS),(0,0))
    def test_17_projection_read_only(self):
        self.step(); before=self.w.verify(); self.assertEqual(self.w.project('local-static','local-static',(1,2,3),(0,0,0))[0],NS); self.assertEqual(self.w.verify(),before)
