import unittest,tempfile,pathlib,copy,subprocess,sys
from src import m0_v17 as w,m0_v16 as old,road_land as land,road_natural as hyd,road_logistics as trade,village_natural as prev_hyd
from src.m0 import Rejected
C=land.CYCLE
class Roads(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=pathlib.Path(self.tmp.name)/'w.db';self.w=w.World(self.path)
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def op(self,op,actor='coordinator',**a):
        s=self.w.snapshot();return self.w.execute(actor,w.command(str(s['version']),s['version'],op,**a),s['generation'])
    def s(self):return self.w.snapshot()
    def step(self,i):return self.op('step',to=i*C)
    def build(self,k='A',p=None):self.op('build',land.ACTORS[k],project_id=k,village=k,plot=p or ('r3c2' if k=='A' else 'r3c3'),kind='road')
    def ready(self):self.build();self.build('B');self.step(1)
    def dispatch(self,k='x'):
        self.op('offer','alice',contract_id=k,seller='A',buyer='B',grain_g=1,price=1,expiry=self.s()['tick']+C);self.op('accept','bob',contract_id=k);self.op('dispatch','alice',contract_id=k)
    def reject(self,f,regex):
        s=self.s()
        with self.assertRaisesRegex(Rejected,regex):f()
        self.assertEqual(s,self.w.verify())
    def test_unbuilt(self):self.dispatch();self.assertEqual(self.s()['trade']['contracts']['x']['due'],2*C)
    def test_half_corridor(self):self.build();self.step(1);self.dispatch();self.assertEqual(self.s()['trade']['contracts']['x']['route'],'base')
    def test_reserved_no_effect(self):self.build();self.build('B');self.assertFalse(land.paved(self.s()['land']));r=self.step(1);self.assertEqual(r['effects'][0]['map_paved_cells'],[])
    def test_road_material_labor(self):
        self.ready();s=self.s();self.assertTrue(land.road_access(s['land'],s['natural']['sea']));self.assertEqual(land.paved(s['land']),land.ROAD_CELLS)
        for k,q in land.summary(s['land'],s['natural']['sea']).items():self.assertEqual((q['built_g'],q['material_stock_g'],q['work_slots'],q['housing'],q['farm_slots']),(2,10,2,3 if k=='A' else 4,8))
    def test_wrong_plot(self):self.reject(lambda:self.build(p='r3c4'),'corridor')
    def test_road_delivery(self):
        self.ready();self.dispatch();r=self.s()['trade']['contracts']['x'];self.assertEqual((r['route'],r['due']),('road',2*C));self.step(2);s=self.w.verify();self.assertEqual(s['trade']['contracts']['x']['status'],'DELIVERED');self.assertEqual(s['trade']['tokens'],{'A':21,'B':19})
    def test_flood_hold_recover(self):
        self.ready();self.dispatch();self.op('sea_level',level_mm=5000);self.step(2);r=self.s()['trade']['contracts']['x'];self.assertEqual((r['status'],r['holds'],r['due']),('HELD',1,3*C));self.op('sea_level',level_mm=0);self.step(3);self.assertEqual(self.w.verify()['trade']['contracts']['x']['status'],'DELIVERED')
    def test_road_map_feedback_next_step(self):
        self.ready();before=self.s()['natural'];expected=copy.deepcopy(before);hyd.step(expected,C,2*C,paved=land.ROAD_CELLS);r=self.step(2);self.assertEqual(r['effects'][0]['map_paved_cells'],sorted(land.ROAD_CELLS));self.assertEqual(self.s()['natural']['elevation_mm'],expected['elevation_mm']);self.assertEqual(self.s()['natural']['suspended_ng'],expected['suspended_ng']);hyd.verify(self.s()['natural'],2*C)
    def test_cancel_no_paving(self):self.build();self.op('cancel_build','alice',project_id='A');self.step(1);self.assertFalse(land.paved(self.s()['land']))
    def test_rollback(self):self.ready();self.reject(lambda:self.op('step',to=2*C,proposals=[{}]),'fields')
    def test_recovery(self):self.ready();self.dispatch();self.step(2);s=self.w.verify();cp=self.w.checkpoint();self.w.close();self.w=w.World(self.path);self.assertEqual(self.w.checkpoint(),cp);self.assertEqual(w.recover_copy(self.path,self.path.with_name('copy.db')),s)
    def test_crash(self):
        self.ready();self.dispatch();s=self.w.verify();self.w.close();script="from src.m0_v17 import World,command;import sys;w=World(sys.argv[1]);s=w.snapshot();w.execute('coordinator',command('step',s['version'],'step',to=500000000),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.w=w.World(self.path)
            if phase=='before':self.assertEqual(self.w.verify(),s);self.w.close()
        self.assertEqual(self.w.verify()['trade']['contracts']['x']['status'],'DELIVERED')
    def test_schema(self):
        p=self.path.with_name('old.db');old.World(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):w.World(p)
    def test_route_tamper(self):self.ready();self.dispatch();s=self.s();s['trade']['contracts']['x']['route']='base';self.assertRaisesRegex(Rejected,'schedule',w.invariant,s)
    def test_no_event_equivalence(self):
        a=old.genesis();b=w.genesis()
        for i in range(1,9):
            a,_=old.apply('coordinator',old.command(str(i),a['version'],'step',to=i*C),a);b,_=w.apply('coordinator',w.command(str(i),b['version'],'step',to=i*C),b);self.assertEqual(a,b)
class Hydraulic(unittest.TestCase):
    def test_face_half(self):
        e={'r0c0':0,'r0c1':0};water={'r0c0':8000000,'r0c1':0};a=hyd.relax(e,water,[],C,1,2,500);b=hyd.relax(e,water,[],C,1,2,500,paved=frozenset(('r0c0',)));self.assertEqual(a[3][0]['amount_ng'],2*b[3][0]['amount_ng']);self.assertEqual(sum(b[0].values()),sum(water.values()))
    def test_invalid_map(self):
        s=hyd.genesis();before=copy.deepcopy(s)
        with self.assertRaisesRegex(Rejected,'MAP paved'):hyd.step(s,0,C,paved=frozenset(('bad',)))
        self.assertEqual(s,before)
    def test_no_road_exact(self):
        a=hyd.genesis();b=copy.deepcopy(a);hyd.step(a,0,C);prev_hyd.step(b,0,C);self.assertEqual(a,b)
if __name__=='__main__':unittest.main()
