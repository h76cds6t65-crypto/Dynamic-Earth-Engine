import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import civil_partition as cp, cycle_envelope as env, m0_v19 as r, core_recovery_audit as audit, road_villages as v
from src.m0 import Rejected, canonical
from test_m0r_cycle_envelope import ready, apply
POLICIES=((1,1),(2,1),(2,2),(7,4),(64,16))

class CivilPartition(unittest.TestCase):
    def test_cases_exact(self):
        states=[r.genesis(),apply(r.genesis(),'coordinator','birth',village='A',count=2),apply(r.genesis(),'coordinator','sea_level',level_mm=5000),apply(r.genesis(),'alice','offer',contract_id='c',seller='A',buyer='B',grain_g=6,price=3,expiry=3*v.CYCLE)]
        states.append(apply(states[1],'coordinator','step',to=v.CYCLE))
        for state in states:
            base=ready(copy.deepcopy(state)); reference=copy.deepcopy(base); rec=env.publish(*reference)
            for policy in POLICIES:
                with self.subTest(policy=policy,version=state['version']):
                    actual=copy.deepcopy(base); got=env.publish(*actual,partition=policy)
                    self.assertEqual(canonical(actual),canonical(reference));self.assertEqual(canonical(got),canonical(rec))
    def test_default_no_worker(self):
        with patch.object(cp,'propose',side_effect=AssertionError('worker on default')):env.publish(*ready())
    def test_active_worker(self):
        with patch.object(cp,'propose',wraps=cp.propose) as spy:
            r.apply('coordinator',r.command('s',0,'step',to=v.CYCLE),r.genesis(),partition=(7,4));self.assertEqual(spy.call_count,1)
    def test_invalid_coverage_and_mutation(self):
        real=cp.gather
        for mode in ('missing','duplicate','unknown','shape','row','receipt'):
            a=ready(); before=canonical(a)
            def corrupt(items,p,w,fn):
                rows=real(items,p,w,fn)
                if mode=='missing':return rows[:-1]
                if mode=='duplicate':return rows+[rows[0]]
                if mode=='unknown':return [('X',*rows[0][1:]),*rows[1:]]
                if mode=='shape':return [None,*rows[1:]]
                if mode=='row':rows[0][1]['grain_g']+=1
                if mode=='receipt':rows[0][2]['consumed_g']+=1
                return rows
            with self.subTest(mode=mode),patch.object(cp,'gather',side_effect=corrupt),self.assertRaises(Rejected):env.publish(*a,partition=(2,2))
            self.assertEqual(canonical(a),before)
    def test_no_mutable_inputs(self):
        rows=v.genesis()['villages'];before=canonical(rows);keys=rows.keys();zeros=dict.fromkeys(keys,0)
        def mutate(item):
            item[1]['health']['anonymous'][0]+=10
            raise RuntimeError('worker failed')
        with patch.object(cp,'_row',side_effect=mutate),self.assertRaisesRegex(RuntimeError,'worker failed'):cp.propose(rows,zeros,zeros,zeros,zeros,frozenset(),0,(2,2))
        self.assertEqual(canonical(rows),before)
    def test_persistent_failure_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'world.db';w=r.World(path,partition=(7,4));p=r.command('s',0,'step',to=v.CYCLE)
            try:
                before=audit.snapshot(w)
                with patch.object(cp,'_row',side_effect=RuntimeError('CIV worker failure')),self.assertRaisesRegex(RuntimeError,'CIV worker failure'):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before);rec=w.execute('coordinator',p,1);self.assertEqual(w.execute('coordinator',p,1),rec);w.checkpoint();fp=audit.fingerprints(w)
            finally:w.close()
            for policy in (None,*POLICIES):
                w=r.World(path,partition=policy)
                try:self.assertEqual(audit.fingerprints(w),fp);self.assertEqual(w.verify()['tick'],v.CYCLE)
                finally:w.close()
    def test_one_worker_no_pool(self):
        with patch('src.partition_reference.ThreadPoolExecutor',side_effect=AssertionError('pool')):env.publish(*ready(),partition=(64,1))
