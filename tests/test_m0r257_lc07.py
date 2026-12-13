import errno, json, os, socket, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(sys.platform=='linux' and os.uname().machine=='x86_64','Linux x86-64 profile')
class KernelLC07(unittest.TestCase):
    def invoke(self,*args,fds=()):
        env={'PATH':os.defpath,'LC_ALL':'C','LC07_SECRET_SENTINEL':'not-for-export'}
        p=subprocess.run([sys.executable,'-I','-S','-B',str(ROOT/'tools/lc07_kernel_reproduce.py'),*args],env=env,capture_output=True,text=True,timeout=30,pass_fds=fds)
        self.assertEqual(p.stderr,'');self.assertNotIn('not-for-export',p.stdout);self.assertNotIn(str(ROOT),p.stdout)
        return p.returncode,json.loads(p.stdout)
    def test_kernel_low_and_partition(self):
        a,x=self.invoke('--low');b,y=self.invoke('--low','--partition','2x2')
        self.assertEqual((a,b),(0,0));self.assertEqual(x['result'],y['result']);self.assertEqual(x['kernel_socket_errno'],[errno.EPERM]*4);self.assertEqual(x['child_socket_errno'],[errno.EPERM]*3);self.assertEqual(x['cpu_count'],1);self.assertLessEqual(x['as_limit_bytes'],134217728)
    def test_explicit_missing_and_repair(self):
        with tempfile.TemporaryDirectory() as d:
            for args,code in [(('--root',d),'SOURCE_MISSING'),(('--simulate-missing-sqlite',),'SQLITE_UNAVAILABLE'),(('--simulate-missing-seccomp',),'KERNEL_FILTER_UNAVAILABLE')]:
                rc,r=self.invoke(*args);self.assertEqual((rc,r['code']),(3,code));self.assertTrue(r['repair'])
    def test_inherited_socket_refused(self):
        a,b=socket.socketpair()
        try:
            rc,r=self.invoke(fds=(a.fileno(),));self.assertEqual((rc,r['code']),(3,'INHERITED_SOCKET'))
        finally:a.close();b.close()
