import copy, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import m1_coast_durable as d
from src.m0 import canonical, digest, Rejected


def raised(f):
    s=d.c.genesis(f);s,_=d.c.change(s,5000);s,_=d.c.change(s,0);return s


class DurableTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_all_factors(self):
        for f in (1,2,4):
            path=self.root/str(f);w=d.World(path,f);s=d.genesis(f)
            try:
                for i,(op,a) in enumerate([('sea_level',{'level_mm':5000}),('sea_level',{'level_mm':0}),('step',{'to':2_500_001}),('step',{'to':5_000_000})]):
                    p=d.command(f,str(i),i,op,**a);s,r=d.apply('coordinator',p,s,f);self.assertEqual(w.execute('coordinator',p,1),r);self.assertEqual(w.execute('coordinator',p,1),r)
                self.assertEqual(w.snapshot(),s);cp=w.checkpoint();self.assertEqual(w.verify(),s)
                self.assertEqual(w.db.execute('SELECT COUNT(*) FROM journal21').fetchone()[0],4)
            finally:w.close()
            w=d.World(path,f)
            try:self.assertEqual(w.snapshot(),s);self.assertEqual(w.checkpoint(),cp)
            finally:w.close()
    def test_real_cfl_retry(self):
        s=raised(1);v=next(x for x in s['cells'] if x['id']=='r0c2');v['q']=[300*v['water_ng']/(d.c.RHO*d.c.KG),0];before=canonical(s)
        x,r,k,dt,reject=d.trial(s,d.CAP);self.assertEqual((dt,reject),(500000,[1000000]));self.assertEqual((x,r,k),d.c.step(s,dt));self.assertEqual(canonical(s),before)
        bound=d.cfl_bound(s);self.assertLess(bound,d.CAP);self.assertEqual(d.trial(s,bound)[4],[])
    def test_cached_direct(self):
        s=raised(1);a,r,k=d.advance(s,5_000_000);b,q,j=d.advance(s,5_000_000,False);self.assertEqual((a,r),(b,q));self.assertLess(k,j)
    def test_non_cfl_atomic(self):
        w=d.World(self.root/'atomic',1);opening=w.snapshot();real=d.c.step;calls=[]
        def fail(s,dt,cached=True):
            calls.append(dt)
            if len(calls)==2:raise Rejected('bad receipt')
            return real(s,dt,cached)
        try:
            with patch.object(d.c,'step',fail):
                with self.assertRaisesRegex(Rejected,'bad receipt'):w.execute('coordinator',d.command(1,'x',0,'step',to=2_000_000),1)
            self.assertEqual(len(calls),2);self.assertEqual(w.snapshot(),opening);self.assertEqual(w.db.execute('SELECT COUNT(*) FROM journal21').fetchone()[0],0);self.assertEqual(w.db.execute('SELECT COUNT(*) FROM outbox21').fetchone()[0],0)
        finally:w.close()
    def test_reject_commands(self):
        w=d.World(self.root/'guards',1)
        try:
            w.execute('coordinator',d.command(1,'first',0,'sea_level',level_mm=5000),1);before=w.snapshot()
            for a,p,g in [('alice',d.command(1,'bad',1,'step',to=1),1),('coordinator',d.command(1,'bad',0,'step',to=1),1),('coordinator',d.command(1,'bad',1,'step',to=1),2),('coordinator',d.command(2,'bad',1,'step',to=1),1),('coordinator',d.command(1,'first',1,'step',to=1),1),('coordinator',d.command(1,'bad',1,'step',to=10_000_001),1),('coordinator',d.command(1,'bad',1,'step',to=0),1),('coordinator',d.command(1,'bad',1,'sea_level',level_mm=10**9),1)]:
                with self.assertRaises(Rejected):w.execute(a,p,g)
            self.assertEqual(w.snapshot(),before)
            w.execute('admin',d.command(1,'rotate',1,'rotate'),1);self.assertEqual(w.snapshot()['generation'],2)
            with self.assertRaises(Rejected):w.execute('coordinator',d.command(1,'bad',2,'step',to=1),1)
        finally:w.close()
    def test_foreign(self):
        p=self.root/'old';w=d.b.World(p);opening=w.snapshot();w.close()
        with self.assertRaises(Rejected):d.World(p,1)
        w=d.b.World(p)
        try:self.assertEqual(w.snapshot(),opening)
        finally:w.close()
    def test_corruption(self):
        for table,col in [('journal21','receipt'),('outbox21','receipt'),('state21','state'),('checkpoint21','hash')]:
            p=self.root/table;w=d.World(p,1);w.execute('coordinator',d.command(1,'sea',0,'sea_level',level_mm=5000),1);w.checkpoint();w.db.execute(f"UPDATE {table} SET {col}='bad'");w.close()
            with self.assertRaises(Rejected):d.World(p,1)
    def test_process_death(self):
        path=self.root/'death';w=d.World(path,1);w.close()
        code="from src import m1_coast_durable as d;import sys;w=d.World(sys.argv[1],1);w.execute('coordinator',d.command(1,'s',0,'step',to=2000000),1,_crash=sys.argv[2])"
        for mode,rc,v in [('before',81,0),('after',82,1)]:
            r=subprocess.run([sys.executable,'-c',code,str(path),mode],capture_output=True,text=True,timeout=30);self.assertEqual(r.returncode,rc,r.stderr);w=d.World(path,1)
            try:self.assertEqual(w.verify()['version'],v);self.assertEqual(w.snapshot()['tick'],v*2_000_000);self.assertEqual(w.db.execute('SELECT COUNT(*) FROM outbox21').fetchone()[0],v)
            finally:w.close()
    def test_config_and_genesis(self):
        for change in [lambda s:s['config'].update(cap_ns=2),lambda s:s['initial'].__setitem__(0,0),lambda s:s.update(tick=1),lambda s:s['coast'].update(factor=2)]:
            s=d.genesis(1);change(s)
            with self.assertRaises(Rejected):d.verify(s,1)


if __name__=='__main__':unittest.main()
