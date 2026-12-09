import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class LC07(unittest.TestCase):
    def invoke(self,*args):
        env={'PATH':os.defpath,'LC_ALL':'C','LC07_SECRET_SENTINEL':'not-for-export'}
        p=subprocess.run([sys.executable,'-I','-S','-B',str(ROOT/'tools/lc07_reproduce.py'),*args],env=env,capture_output=True,text=True,timeout=60)
        self.assertEqual(p.stderr,'');self.assertNotIn('not-for-export',p.stdout);self.assertNotIn(str(ROOT),p.stdout)
        return p.returncode,json.loads(p.stdout)
    def test_clean_serial_and_partition(self):
        a,x=self.invoke();b,y=self.invoke('--partition','2x2');self.assertEqual((a,b),(0,0));self.assertEqual(x['result'],y['result']);self.assertEqual(x['network_guard'],'python_audit_only')
    def test_missing_sqlite(self):
        code,x=self.invoke('--simulate-missing-sqlite');self.assertEqual((code,x['code']),(3,'SQLITE_UNAVAILABLE'))
    def test_missing_source(self):
        with tempfile.TemporaryDirectory() as d:
            code,x=self.invoke('--root',d);self.assertEqual((code,x['code']),(3,'SOURCE_MISSING'))
    @unittest.skipUnless(sys.platform.startswith('linux'),'Linux resource limit fixture')
    def test_low_memory(self):
        a,x=self.invoke();b,y=self.invoke('--low-memory');self.assertEqual((a,b),(0,0));self.assertEqual(x['result'],y['result']);self.assertTrue(y['low_memory'])
