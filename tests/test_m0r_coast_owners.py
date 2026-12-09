import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import coast_owners as c, road_natural as hyd, m0_v19 as r, m0_v18 as old, core_recovery_audit as audit
from src.m0 import Rejected
from tools.experiment_m0r08 import exercise

class CoastOwners(unittest.TestCase):
    def test_boundary_parity(self):
        for f in (1,2,4):
            a=hyd.genesis(f);b=copy.deepcopy(a)
            for level in (5000,0,-500):
                self.assertEqual(hyd.change(a,0,level),hyd.change(b,0,level,owned_coast=True));self.assertEqual(a,b)
    def test_invalid_level(self):
        s=hyd.genesis();before=copy.deepcopy(s);g=hyd.verify(s,0)
        for z in (True,1.5,10**20):
            with self.assertRaises(Rejected):c.reconcile(s,z,g)
            self.assertEqual(s,before)
    def test_owner_contract(self):
        s=hyd.genesis();g=hyd.verify(s,0)
        for key,field,val in [('sea_level_mm','owner','GEO'),('sea_mask/r0c0','unit','ng'),('water_ng/r0c0','mutable',False),('water_ng/r0c0','mutable',1),('sediment_out_ng','frame','wrong')]:
            x=copy.deepcopy(s);x['config']['registry'][key][field]=val;before=copy.deepcopy(x)
            with self.assertRaises(Rejected):c.reconcile(x,0,g)
            self.assertEqual(x,before)
    def test_wrong_map(self):
        s=hyd.genesis();before=copy.deepcopy(s);g=hyd.verify(s,0)
        with patch.object(c,'_map_stage',return_value=[]),self.assertRaises(Rejected):c.reconcile(s,5000,g)
        self.assertEqual(s,before)
    def test_wrong_write_set(self):
        s=hyd.genesis();before=copy.deepcopy(s);g=hyd.verify(s,0);real=c._hyd_stage
        def bad(*a):
            p,f=real(*a);p['bed_solid_ng']={};return p,f
        with patch.object(c,'_hyd_stage',side_effect=bad),self.assertRaises(Rejected):c.reconcile(s,5000,g)
        self.assertEqual(s,before)
    def test_bad_ledger(self):
        s=hyd.genesis();before=copy.deepcopy(s);g=hyd.verify(s,0);real=c._hyd_stage
        def bad(*a):
            p,f=real(*a);f['sea_in_ng']+=1;return p,f
        with patch.object(c,'_hyd_stage',side_effect=bad),self.assertRaises(Rejected):c.reconcile(s,5000,g)
        self.assertEqual(s,before)
    def test_both_profiles_and_adaptive(self):
        with tempfile.TemporaryDirectory() as root,patch.object(c,'reconcile',wraps=c.reconcile) as spy:
            for profile in ('civil','natural'):
                self.assertEqual(len(exercise(root,profile)['events']),4)
            self.assertGreater(spy.call_count,4)
    def test_db_rollback_after_stage(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'w.db');real=c.reconcile
            try:
                before=audit.snapshot(w);p=r.command('flood',0,'sea_level',level_mm=5000)
                def bad(*a):real(*a);raise Rejected('injected post stage failure')
                with patch.object(c,'reconcile',side_effect=bad),self.assertRaises(Rejected):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before);w.execute('coordinator',p,1);self.assertEqual(w.verify()['natural']['sea_level_mm'],5000)
            finally:w.close()
    def test_legacy(self):
        s=old.genesis('natural')
        with patch.object(c,'reconcile',side_effect=AssertionError):
            for i,(op,args) in enumerate([('sea_level',dict(level_mm=5000)),('step',dict(to=250000000))]):s,_=old.apply('coordinator',old.command(str(i),i,op,profile='natural',**args),s)
        self.assertEqual(s['version'],2)
if __name__=='__main__':unittest.main()
