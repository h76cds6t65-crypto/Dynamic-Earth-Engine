import unittest, copy, tempfile, pathlib
from dataclasses import replace
from unittest.mock import patch
from src import hyd_irrigation as h, road_villages as v, road_natural as hyd, m0_v19 as r, core_recovery_audit as audit
from src.m0 import Rejected,MAX
from tools.experiment_m0r03 import fixture, compare_cycle, compare_world,C
from tools.experiment_m0r02 import transfer

class Irrigation(unittest.TestCase):
    def test_dry(self):self.assertEqual(compare_cycle(0)['used_ng'],0)
    def test_subrecipe(self):self.assertEqual(compare_cycle(1)['used_ng'],0)
    def test_shortage(self):self.assertEqual(compare_cycle(v.WATER)['used_ng'],v.WATER)
    def test_suspension_reserve(self):self.assertEqual(compare_cycle(v.WATER,1)['used_ng'],0);self.assertEqual(compare_cycle(v.WATER+1,1)['remaining_ng'],1)
    def test_flood(self):self.assertEqual(compare_cycle(0,flood=True)['used_ng'],0)
    def test_abundant(self):self.assertGreater(compare_cycle(20*v.WATER)['used_ng'],0)
    def test_detached_quote(self):
        n=fixture(v.WATER)['natural'];q=h.quote(n,C);before=copy.deepcopy(n);self.assertEqual(q,h.quote_reference(n,C));self.assertEqual(n,before);h.withdraw(n,q,v.WATER);hyd.verify(n,C);self.assertEqual(n['water_ng'][h.INTAKE],0)
        with self.assertRaises(Rejected):h.withdraw(n,q,0)
    def reject(self,n,q,amount):
        before=copy.deepcopy(n)
        with self.assertRaises(Rejected):h.withdraw(n,q,amount)
        self.assertEqual(n,before)
    def test_wrong_amount(self):
        n=fixture(v.WATER)['natural'];q=h.quote(n,C)
        for a in [-1,True,1.5,v.WATER+1]:self.reject(n,q,a)
    def test_stale_and_forged(self):
        n=fixture(v.WATER)['natural'];q=h.quote(n,C)
        for bad in [replace(q,stock=q.stock+1),replace(q,suspended=False),replace(q,tick=C-1),replace(q,sink=1),replace(q,config_hash='bad'),None]:self.reject(n,bad,0)
        n['water_ng'][h.INTAKE]-=1;self.reject(n,q,0)
    def test_overflow(self):
        # local staged arithmetic guard, intentionally not a valid full world
        n=fixture(v.WATER)['natural'];n['irrigation_out_ng']=MAX;q=h.quote(n,C);self.reject(n,q,1)
    def test_wrong_owner(self):
        n=fixture(v.WATER)['natural'];q=h.quote(n,C);n['config']['registry']['water_ng/'+h.INTAKE]['owner']='CIV';self.reject(n,q,1)
    def test_legacy_db_replay(self):
        with tempfile.TemporaryDirectory() as root:self.assertEqual(len(compare_world(root)['events']),9)
    def test_schema19_uses_hyd(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(pathlib.Path(root)/'world.db')
            try:
                with patch.object(v,'_legacy_withdraw',side_effect=AssertionError('legacy path')):
                    w.execute('coordinator',r.command('step',0,'step',to=C),1);w.verify()
                s=w.snapshot();self.assertGreater(s['natural']['irrigation_out_ng'],0)
            finally:w.close()
    def test_late_proposal_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(pathlib.Path(root)/'world.db')
            try:
                before=audit.snapshot(w);bad=transfer('bad',values=(1,30000));p=r.command('bad',0,'step',to=C,proposals=[bad])
                with patch.object(h,'withdraw',wraps=h.withdraw) as observed:
                    with self.assertRaises(Rejected):w.execute('coordinator',p,1)
                    self.assertEqual(observed.call_count,1)
                self.assertEqual(audit.snapshot(w),before)
            finally:w.close()
    def test_natural_profile_never_calls(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(pathlib.Path(root)/'world.db',profile='natural')
            try:
                with patch.object(h,'withdraw',side_effect=AssertionError('civilization disabled')):w.execute('coordinator',r.command('step',0,'step',profile='natural',to=C),1);w.verify()
            finally:w.close()
