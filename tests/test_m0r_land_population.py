import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as r, road_land as land, demography as demo, core_recovery_audit as audit
from src.m0 import MAX,Rejected
from tools.experiment_m0r05 import C, exercise, sequence

class OwnerTests(unittest.TestCase):
    def test_map_budget_reject(self):
        s=r.genesis();original=copy.deepcopy(s)
        for budget in ({'A':-1,'B':0},{'A':True,'B':0},{'A':1},{'A':MAX+1,'B':0}):
            with self.assertRaises(Rejected):land.progress_owned(s['land'],s['natural'],budget,C)
            self.assertEqual(s,original)
    def test_map_postcheck_reject(self):
        s=r.genesis();before=copy.deepcopy(s);old=land.progress
        def corrupt(l,*args):
            result=old(l,*args);l['projects']['bad']={};return result
        with patch.object(land,'progress',side_effect=corrupt),self.assertRaises(Rejected):land.progress_owned(s['land'],s['natural'],{'A':0,'B':0},C)
        self.assertEqual(s,before)
    def test_population_overflow_no_partial_mutation(self):
        s=r.genesis();v=s['civil']['villages']['A'];v['demography']['births']=MAX;v['demography']['deaths']=MAX
        before=copy.deepcopy(s)
        with self.assertRaises(Rejected):demo.owned_action(s['civil']['villages'],tuple(s['natural']['sea']),0,'coordinator','birth',{'village':'A','count':1},C,{'A':3,'B':4})
        self.assertEqual(s,before)
    def test_population_postcheck(self):
        s=r.genesis();before=copy.deepcopy(s);old=demo._action
        def corrupt(v,*args):
            receipt=old(v,*args);v['A']['population']+=1;return receipt
        with patch.object(demo,'_action',side_effect=corrupt),self.assertRaises(Rejected):demo.owned_action(s['civil']['villages'],(),0,'coordinator','birth',{'village':'A','count':1},C,{'A':3,'B':4})
        self.assertEqual(s,before)
    def test_real_sequences_and_entry_calls(self):
        with tempfile.TemporaryDirectory() as root,patch.object(land,'progress_owned',wraps=land.progress_owned) as lp,patch.object(demo,'owned_action',wraps=demo.owned_action) as dp:
            for kind in ('population','flood'):self.assertTrue(exercise(root,kind)['events'])
            self.assertGreater(lp.call_count,0);self.assertGreater(dp.call_count,0)
    def test_map_db_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'w.db');old=land.progress_owned
            try:
                a,op,args=sequence('population')[0];w.execute(a,r.command('build',0,op,**args),1);before=audit.snapshot(w)
                def fail(*a,**kw):old(*a,**kw);raise Rejected('after MAP staging')
                cmd=r.command('step',1,'step',to=C)
                with patch.object(land,'progress_owned',side_effect=fail),self.assertRaises(Rejected):w.execute('coordinator',cmd,1)
                self.assertEqual(audit.snapshot(w),before);w.execute('coordinator',cmd,1);self.assertEqual(w.verify()['land']['projects']['house']['status'],'COMPLETE')
            finally:w.close()
    def test_population_db_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'w.db');old=demo.owned_action
            try:
                before=audit.snapshot(w);cmd=r.command('birth',0,'birth',village='A',count=1)
                def fail(*a,**kw):old(*a,**kw);raise Rejected('after CIV staging')
                with patch.object(demo,'owned_action',side_effect=fail),self.assertRaises(Rejected):w.execute('coordinator',cmd,1)
                self.assertEqual(audit.snapshot(w),before);w.execute('coordinator',cmd,1);self.assertEqual(w.verify()['civil']['villages']['A']['population'],4)
            finally:w.close()
    def test_legacy_does_not_use_new_entries(self):
        from src import m0_v18 as old
        s=old.genesis()
        with patch.object(land,'progress_owned',side_effect=AssertionError),patch.object(demo,'owned_action',side_effect=AssertionError):
            for i,(op,kw) in enumerate([('birth',dict(village='A',count=1)),('step',dict(to=C))]):s,_=old.apply('coordinator',old.command(str(i),i,op,**kw),s)
        self.assertEqual(s['civil']['villages']['A']['population'],4)
if __name__=='__main__':unittest.main()
