import unittest,tempfile,pathlib,subprocess,sys
from copy import deepcopy
from src import spatial as s,sediment as old
from src.m0 import Rejected
from src.m0_v10 import World,command,recover_copy,movement
from src.m0_v9 import World as OldWorld
from tools.experiment_spatial import analytical

class Spatial(unittest.TestCase):
    def test_geometry(self):
        for rows,cols in [(1,1),(2,3),(5,5),(10,10),(20,20),(64,1)]:
            g=s.geometry(rows,cols,500);self.assertEqual(len(g[0]),rows*cols);self.assertEqual(len(g[2]),rows*(cols-1)+cols*(rows-1));self.assertEqual(len(set(g[2])),len(g[2]));self.assertEqual(g,s.cached_geometry(rows,cols,500));self.assertLessEqual(max(len(a) for _,a in g[3]),4)
    def test_invalid_geometry(self):
        for x in [(0,1,500),(65,1,500),(True,1,500),(1,1,0),(1,1,500.0)]:
            with self.assertRaises(Rejected):s.cached_geometry(*x)
    def test_initial_stock(self):
        x=[s.genesis(f) for f in (1,2,4)]
        for k in ('initial_ng','initial_solid_ng'):self.assertEqual(len({a[k] for a in x}),1)
        for a in x:
            s.verify(a,0);self.assertEqual(len(a['sea']),3*a['config']['factor']**2);self.assertEqual(len(a['water_ng'])*a['config']['area_mm2'],25*10**6)
    def test_sea_refine(self):
        x=[s.genesis(f) for f in (1,2,4)]
        for a in x:s.change(a,0,5000);s.change(a,0,0);s.verify(a,0)
        self.assertEqual(len({sum(a['water_ng'].values()) for a in x}),1)
    def test_legacy_equivalence(self):
        x=s.genesis(1);y=old.genesis()
        for level in (5000,0):s.change(x,0,level);old.change(y,0,level)
        for i in range(3):s.fixed_step(x,i*s.NS,(i+1)*s.NS);old.step(y,i*s.NS,(i+1)*s.NS)
        for k in ('water_ng','elevation_mm','bed_solid_ng','suspended_ng','sediment_out_ng','sea','sea_in_ng','sea_out_ng','rain_in_ng'):self.assertEqual(x[k],y[k],k)
    def test_boundary_no_wrap(self):
        g=s.geometry(2,12,500);adj=dict(g[3]);self.assertNotIn('r1c0',adj['r0c11']);self.assertIn('r1c11',adj['r0c11'])
    def test_step_cap_atomic(self):
        x=s.genesis(4);prior=deepcopy(x)
        with self.assertRaisesRegex(Rejected,'step cap'):s.step(x,0,s.NS)
        self.assertEqual(x,prior)
    def test_config_tamper(self):
        x=s.genesis();x['config']['side_mm']=1000
        with self.assertRaisesRegex(Rejected,'config'):s.verify(x,0)
    def test_basin(self):
        for f in (1,2,4):
            x=s.genesis(f);self.assertNotIn(f'r{2*f}c{2*f}',x['sea']);s.change(x,0,2000);self.assertIn(f'r{2*f}c{2*f}',x['sea'])
    def test_lake_at_rest(self):
        g=s.geometry(2,3,500);e={k:i*10 for i,k in enumerate(g[0])};w={k:(100-e[k])*g[-2] for k in e};r=s.relax(e,w,(),g[-1],2,3,500);self.assertEqual(r[0],w);self.assertFalse(r[3])
    def test_dry_sill(self):
        g=s.geometry(1,2,250);a,b=g[0];e={a:0,b:100};w={a:50*g[-2],b:0};self.assertEqual(s.relax(e,w,(),g[-1],1,2,250)[0],w)
        w[a]=200*g[-2];r=s.relax(e,w,(),g[-1],1,2,250);self.assertGreater(r[0][b],0);self.assertEqual(sum(r[0].values()),sum(w.values()))
    def test_analytic_refinement(self):
        a=[analytical(f) for f in (1,2,4)];self.assertGreater(a[0]['error_mm'],a[1]['error_mm']);self.assertGreater(a[1]['error_mm'],a[2]['error_mm']);self.assertTrue(all(x['water_residual_ng']==0 for x in a))
    def test_cache_equivalence(self):
        a,b=(analytical(2,cached=c) for c in (False,True));self.assertEqual(a['state_hash'],b['state_hash']);self.assertEqual(a['receipt_hash'],b['receipt_hash'])
    def test_adaptive_mass(self):
        x=s.genesis(2);s.change(x,0,5000);s.change(x,0,0);r=s.step(x,0,s.NS//4);s.verify(x,s.NS//4);self.assertEqual(r['accepted'][0]['start'],0);self.assertEqual(r['accepted'][-1]['end'],s.NS//4)

class Integration(unittest.TestCase):
    def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.d.name)/'world.db';self.w=World(self.p)
    def tearDown(self):self.w.close();self.d.cleanup()
    def op(self,op,actor='coordinator',**kw):
        x=self.w.snapshot();return self.w.execute(actor,command(str(x['version']),x['version'],op,**kw),x['generation'])
    def test_replay(self):
        self.op('sea_level',level_mm=5000);self.op('sea_level',level_mm=0);self.op('step',to=s.NS//4);x=self.w.verify();h=self.w.checkpoint();self.w.close();self.w=World(self.p);self.assertEqual(x,self.w.verify());self.assertEqual(h,self.w.checkpoint())
    def test_event_boundary(self):
        self.op('schedule',actor='alice',event_id='a',due=s.NS//8,priority=0,move=movement());x=self.w.verify()
        with self.assertRaisesRegex(Rejected,'split at event'):self.op('step',to=s.NS//4)
        self.assertEqual(self.w.verify(),x);self.op('step',to=s.NS//8);self.assertEqual(self.w.verify()['stock']['water']['A'],69999)
    def test_crash(self):
        x=self.w.verify();self.w.close();script="from src.m0_v10 import World,command; import sys; w=World(sys.argv[1]);w.execute('coordinator',command('x',0,'step',to=250000000),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            p=subprocess.run([sys.executable,'-c',script,str(self.p),phase],capture_output=True);self.assertEqual(p.returncode,code,p.stderr);self.w=World(self.p)
            if phase=='before':self.assertEqual(self.w.verify(),x);self.w.close()
        y=self.w.verify();self.assertEqual(y['tick'],s.NS//4);self.w.execute('coordinator',command('x',0,'step',to=s.NS//4),1);self.assertEqual(self.w.verify(),y)
    def test_recover(self):
        self.op('step',to=s.NS//4);x=self.w.verify();h=self.w.checkpoint();self.w.db.execute("UPDATE state10 SET state='{}'");p=pathlib.Path(self.d.name)/'recovered.db';self.assertEqual(recover_copy(self.p,p),x);w=World(p)
        try:self.assertEqual(w.checkpoint(),h)
        finally:w.close()
    def test_no_migration(self):
        p=pathlib.Path(self.d.name)/'old.db';OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
