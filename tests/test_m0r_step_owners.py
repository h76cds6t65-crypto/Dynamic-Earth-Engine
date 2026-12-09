import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import step_owners as o,road_natural as hyd,m0_v19 as r,m0_v18 as old,core_recovery_audit as audit
from src.m0 import Rejected

class StepOwners(unittest.TestCase):
    def test_fixed_parity(self):
        for f in (1,2,4):
            for z in (0,5000,-500):
                a=hyd.genesis(f);hyd.change(a,0,z,owned_coast=True);b=copy.deepcopy(a);end=hyd.verify(a,0)[-1]//2
                self.assertEqual(hyd.fixed_step(a,0,end,owned_coast=True),hyd.fixed_step(b,0,end,owned_coast=True,owned_step=True));self.assertEqual(a,b)
    def test_adaptive_parity(self):
        for f in (1,2,4):
            a=hyd.genesis(f);b=copy.deepcopy(a);end=hyd.verify(a,0)[-1]//2
            self.assertEqual(hyd.step(a,0,end,owned_coast=True),hyd.step(b,0,end,owned_coast=True,owned_step=True));self.assertEqual(a,b)
    def direct(self,s,start=0,end=10000000):
        return o.publish(s,start,end,hyd.verified_geometry(s),hyd.relax,hyd.elevations)
    def test_bad_contract(self):
        for key,field,value in [('water_ng/r0c0','owner','GEO'),('bed_solid_ng/r0c0','unit','mm'),('elevation_mm/r0c0','mutable',1),('rain_rate_ng_m2_s/r0c0','mutable',0),('rain_in_ng','frame','bad')]:
            s=hyd.genesis();g=hyd.verified_geometry(s);s['config']['registry'][key][field]=value;before=copy.deepcopy(s)
            with self.assertRaises(Rejected):o.publish(s,0,10000000,g,hyd.relax,hyd.elevations)
            self.assertEqual(s,before)
    def test_clock(self):
        s=hyd.genesis();before=copy.deepcopy(s)
        for a,b in ((1,100),(False,100),(0,True),(0,0),(0,10**10)):
            with self.assertRaises(Rejected):self.direct(s,a,b)
            self.assertEqual(s,before)
    def test_water_ledger(self):
        s=hyd.genesis();before=copy.deepcopy(s);real=o._hyd
        def bad(*args):
            w,i,u,m,r=real(*args);return w,i+1,u,m,r
        with patch.object(o,'_hyd',side_effect=bad),self.assertRaises(Rejected):self.direct(s)
        self.assertEqual(s,before)
    def test_solid_receipt(self):
        s=hyd.genesis();before=copy.deepcopy(s);real=o._solid
        def bad(*args):
            b,w,r=real(*args);r['eroded_ng']['r0c0']+=1;return b,w,r
        with patch.object(o,'_solid',side_effect=bad),self.assertRaises(Rejected):self.direct(s)
        self.assertEqual(s,before)
    def test_unauthorized_receipt(self):
        s=hyd.genesis();before=copy.deepcopy(s);real=o._solid
        def bad(*args):
            b,w,r=real(*args);r['solver_tick']=5;return b,w,r
        with patch.object(o,'_solid',side_effect=bad),self.assertRaises(Rejected):self.direct(s)
        self.assertEqual(s,before)
    def test_db_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'world.db',profile='natural');real=o.publish
            try:
                before=audit.snapshot(w);p=r.command('step',0,'step',profile='natural',to=250000000)
                def fault(*a,**kw):real(*a,**kw);raise Rejected('injected after stage')
                with patch.object(o,'publish',side_effect=fault),self.assertRaises(Rejected):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before);receipt=w.execute('coordinator',p,1);self.assertEqual(receipt,w.execute('coordinator',p,1));self.assertEqual(w.verify()['natural']['solver_tick'],250000000)
            finally:w.close()
    def test_schema18_legacy(self):
        s=old.genesis('natural')
        with patch.object(o,'publish',side_effect=AssertionError):s,_=old.apply('coordinator',old.command('step',0,'step',profile='natural',to=250000000),s)
        self.assertEqual(s['natural']['solver_tick'],250000000)
if __name__=='__main__':unittest.main()
