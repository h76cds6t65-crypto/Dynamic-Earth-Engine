import copy,unittest,tempfile
from pathlib import Path
from src import m0_v19 as r
from src.e047_prefix_audit import reference,running
from tools.experiment_m0r251_e047 import sequence,check,rejected,raw

class IntegratedE047(unittest.TestCase):
    def test_audit_rejects_corrupted_ledgers(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'w.db')
            try:
                for i,(actor,op,args) in enumerate(sequence()[:2]):
                    before=w.snapshot();receipt=w.execute(actor,r.command('case'+str(i),i,op,**args),1);after=w.snapshot()
                check(before,after,op,args,receipt)
                for path in [('civil','villages','A','grain_g'),('civil','villages','A','population'),('civil','villages','A','irrigation_ng'),('natural','water_ng','r2c2'),('natural','bed_solid_ng','r2c2'),('trade','tokens','A')]:
                    wrong=copy.deepcopy(after);parent=wrong
                    for k in path[:-1]:parent=parent[k]
                    parent[path[-1]]+=1
                    with self.subTest(path=path),self.assertRaises(AssertionError):check(before,wrong,op,args,receipt)
            finally:w.close()
    def test_fresh_key_duplicate_dispatch(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'w.db')
            try:
                for i,(actor,op,args) in enumerate(sequence()[:9]):w.execute(actor,r.command('case'+str(i),i,op,**args),1)
                self.assertIn('dispatch',rejected(w,lambda:w.execute('alice',r.command('duplicate-new-key',9,'dispatch',contract_id='e047'),1)))
            finally:w.close()
    def test_prefix_reference(self):
        vectors=[(2,-3,0),(-4,5,2),(0,0,0)]
        self.assertEqual(running(vectors),[(2,-3,0),(-2,2,2),(-2,2,2)])
        for n in (0,1,11,64):self.assertEqual(reference(vectors*n),running(vectors*n))

if __name__=='__main__':unittest.main()
