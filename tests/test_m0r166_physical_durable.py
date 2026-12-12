import json,tempfile,unittest
from src.m0 import Rejected,digest
from src.physical_durable_candidate import World,command
from tools.experiment_m0r166_physical_durable import case,make_plan,science,dump

class PhysicalDurable(unittest.TestCase):
    def test_process_recovery(self):
        r=science();self.assertEqual((r['cases'],r['commits'],r['process_exits'],r['retry_checks'],r['corruption_rejected']),(4,8,16,16,16))
    def test_sequence_not_native_version(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,df=case(0);w=World(d+'/x',c,s);p=make_plan(0,w,s,df)
            a=json.loads(w.execute(p[0][0]));b=json.loads(w.execute(p[1][0]));self.assertEqual((a['seq'],a['end_version'],b['seq'],b['end_version']),(1,6,2,14));w.close()
    def test_stale_foreign_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,df=case(0);w=World(d+'/x',c,s);p=make_plan(0,w,s,df);cmd=p[0][0];w.execute(cmd);before=dump(w)
            for bad in (dict(cmd,id='new'),dict(cmd,identity='foreign'),dict(cmd,tick=1),dict(cmd,seq=True)):
                with self.assertRaises(Rejected):w.execute(bad)
            self.assertEqual(dump(w),before);w.close()
    def test_reopen_terminal_retry(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,df=case(1);path=d+'/x';w=World(path,c,s);p=make_plan(1,w,s,df);a=w.execute(p[0][0]);b=w.execute(p[1][0]);final=w.verify();w.close();w=World(path,c,s)
            self.assertEqual(w.execute(p[0][0]),a);self.assertEqual(w.execute(p[1][0]),b);self.assertEqual(w.verify(),final)
            with self.assertRaises(Rejected):w.execute(command(w,final,2,'new','water',{}))
            w.close()
    def test_genesis_identity(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,df=case(0);path=d+'/x';w=World(path,c,s);w.close();s['state']['land']['water']['A']+=1
            with self.assertRaises(Rejected):World(path,c,s)
    def test_receipt_bytes_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            c,s,df=case(2);w=World(d+'/x',c,s);p=make_plan(2,w,s,df);a=w.execute(p[0][0]);self.assertEqual(a,w.execute(p[0][0],indexed=False));self.assertEqual(w.checkpoint(),json.loads(a)['after']);self.assertEqual(digest(w.verify()),json.loads(a)['after']);w.close()
