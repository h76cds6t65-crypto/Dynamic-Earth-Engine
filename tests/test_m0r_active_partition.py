import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as r,m0_v18 as legacy,road_natural as hyd,partition_reference as pr,core_recovery_audit as audit
from src.m0 import Rejected
from tools.experiment_m0r10 import world_run

class ActivePartition(unittest.TestCase):
    def test_policy_rejected(self):
        for p in ([],(1,), (True,1),(1,True),(0,1),(65,1),(1,17),(1,0)):
            with self.assertRaises(Rejected):r.apply('coordinator',r.command('a',0,'step',profile='natural',to=250000000),r.genesis('natural'),partition=p)
            with tempfile.TemporaryDirectory() as root:
                path=Path(root)/'w.db'
                with self.assertRaises(Rejected):r.World(path,partition=p)
                self.assertFalse(path.exists())
    def test_active_and_serial_default(self):
        s=r.genesis('natural');p=r.command('a',0,'step',profile='natural',to=250000000)
        with patch.object(pr,'relax',wraps=pr.relax) as spy:
            a,ar=r.apply('coordinator',p,s);self.assertEqual(spy.call_count,0)
            b,br=r.apply('coordinator',p,s,partition=(7,4));self.assertGreater(spy.call_count,0)
        self.assertEqual((a,ar),(b,br));self.assertEqual(s,r.genesis('natural'))
    def test_legacy_not_partitioned(self):
        s=legacy.genesis('natural');p=legacy.command('a',0,'step',profile='natural',to=250000000)
        with patch.object(pr,'relax',side_effect=AssertionError):legacy.apply('coordinator',p,s)
    def test_partition_requires_owned_step(self):
        s=hyd.genesis();prior=copy.deepcopy(s)
        for f in (hyd.step,hyd.fixed_step):
            with self.assertRaises(Rejected):f(s,0,250000000,partition=(2,2))
            self.assertEqual(s,prior)
    def test_partition_not_payload(self):
        s=r.genesis('natural');p=r.command('a',0,'step',profile='natural',to=250000000,partition=[2,2])
        with self.assertRaises(Rejected):r.apply('coordinator',p,s)
    def test_worker_failure_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'w.db',profile='natural',partition=(7,4))
            try:
                before=audit.snapshot(w);p=r.command('a',0,'step',profile='natural',to=250000000)
                real=pr.gather
                def injected(items,partitions,workers,fn):
                    def fail(batch):
                        fn(batch);raise RuntimeError('injected worker failure')
                    return real(items,partitions,workers,fail)
                with patch.object(pr,'gather',side_effect=injected),self.assertRaisesRegex(RuntimeError,'injected worker failure'):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before)
                a=w.execute('coordinator',p,1);self.assertEqual(a,w.execute('coordinator',p,1));self.assertEqual(w.verify()['tick'],250000000)
            finally:w.close()
    def test_world_cross_policy_civil(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:self.assertEqual(world_run(a,'civil',None),world_run(b,'civil',(7,4)))
    def test_world_cross_policy_natural(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:self.assertEqual(world_run(a,'natural',None),world_run(b,'natural',(64,2)))
    def test_one_worker_does_not_start_pool(self):
        with patch.object(pr,'ThreadPoolExecutor',side_effect=AssertionError):self.assertEqual(sorted(pr.gather(list(range(4)),64,1,lambda x:x)),list(range(4)))
if __name__=='__main__':unittest.main()
