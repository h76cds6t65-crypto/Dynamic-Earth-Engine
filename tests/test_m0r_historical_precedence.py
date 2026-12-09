import io
import tempfile
import unittest
import warnings
from dataclasses import FrozenInstanceError
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from src.m0 import Rejected
from src import historical_precedence as h
from src import spec_precedence as old

GUIDE=Path(__file__).resolve().parents[1]/'guidance/Dynamic_Earth_Engine_v0.11.zip'

class HistoricalPrecedenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot=h.load(GUIDE)

    def test_inventory_and_pins(self):
        s=self.snapshot
        self.assertEqual(len(s.inventory()),10)
        self.assertEqual(sum(n for v,n,_ in s.inventory() if v!=h.CURRENT),234)
        for v,n,pin in s.inventory():
            if v!=h.CURRENT:self.assertEqual((n,pin),(h.BASELINES[v][2],h.BASELINES[v][1]))

    def test_independent_originals_all_versions(self):
        with ZipFile(GUIDE) as outer:
            for version,(name,pin,_) in h.BASELINES.items():
                with self.subTest(version=version):
                    data=outer.read(h.ROOT+'historical_baselines/'+name)
                    self.assertEqual(sha256(data).hexdigest(),pin)
                    with ZipFile(io.BytesIO(data)) as z:
                        prefix='Dynamic_Earth_Engine_'+version+'/' if version.startswith('v') else ''
                        raw=z.read(prefix+'README.md')
                    row=self.snapshot.original(version,'README.md')
                    self.assertEqual(row.raw,raw)
                    self.assertEqual(row.sha256,sha256(raw).hexdigest())

    def test_all_scoped_rules(self):
        findings=set()
        with ZipFile(GUIDE) as outer:
            for key in sorted(h.RULES):
                with self.subTest(key=key):
                    a,v,p,c,t=key; findings.add(a)
                    result=self.snapshot.resolve(*key)
                    data=outer.read(h.ROOT+'historical_baselines/'+h.BASELINES[v][0])
                    with ZipFile(io.BytesIO(data)) as nested:
                        prefix='Dynamic_Earth_Engine_'+v+'/' if v.startswith('v') else ''
                        self.assertEqual(result['old'].raw,nested.read(prefix+p))
                    self.assertEqual(result['current'].raw,outer.read(h.ROOT+c))
                    self.assertEqual(result['authority'].raw,outer.read(h.ROOT+h.AUTHORITY))
                    self.assertIn(result['authority_row'],result['authority'].raw.decode())
                    self.assertEqual(result['disposition'],result['authority_row'].strip('|').split('|')[2].strip())
        self.assertEqual(findings,{f'I11-{i:02}' for i in range(1,15)})
        self.assertEqual(len(h.RULES),21)

    def test_reject_unknown_reversed_versions_and_topic(self):
        for a,v,p,c,t in h.RULES:
            for bad in ((a,v,p,c,t+'!'),(a,v,c,p,t),(a,'v0.01',p,c,t),(a,h.CURRENT,p,c,t),('F99',v,p,c,t)):
                with self.assertRaises(Rejected):self.snapshot.resolve(*bad)
        for x in (None,True,[],{}):
            with self.assertRaises(Rejected):self.snapshot.resolve(x,'r6','README.md',h.PLAY,'reading_entry')

    def test_reject_invalid_source(self):
        for v,p in [('v0.09','README.md'),('r6','../README.md'),('r6','/README.md'),('r6','./README.md'),('r6','a//b'),('r6','a\\b'),('r6','a\x00b'),('r6','missing.md'),([], 'README.md'),('r6',[])]:
            with self.assertRaises(Rejected):self.snapshot.original(v,p)

    def test_snapshot_immutable(self):
        s=self.snapshot
        with self.assertRaises(TypeError):s._archives['r6']['README.md']=b'bad'
        with self.assertRaises(TypeError):s._archives['r6']={}
        with self.assertRaises(TypeError):s._rows['I11-01']=('bad','bad')
        with self.assertRaises(FrozenInstanceError):s._pins={}
        with self.assertRaises(FrozenInstanceError):s.original('r6','README.md').raw=b'bad'
        a=sorted(h.RULES)[0]; r=s.resolve(*a); r['disposition']='bad'
        self.assertNotEqual(s.resolve(*a)['disposition'],'bad')

    def test_changed_file_requires_new_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'guide.zip'; path.write_bytes(GUIDE.read_bytes())
            s=h.load(path); original=s.original('r6','README.md')
            raw=bytearray(path.read_bytes());raw[-1]^=1;path.write_bytes(raw)
            with self.assertRaises(Rejected):h.load(path)
            self.assertEqual(s.original('r6','README.md'),original)
            path.unlink()
            with self.assertRaises(Rejected):h.load(path)

    def test_bad_manifest_and_duplicate_member(self):
        for entries in [[('a',b'x')],[('a',b'x'),('SHA256SUMS.txt',b'0'*64+b'  a\n')], [('a',b'x'),('a',b'y')],[('../a',b'x')]]:
            buf=io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                with ZipFile(buf,'w') as z:
                    for p,b in entries:z.writestr(p,b)
            with self.assertRaises(Rejected):h._members(buf.getvalue(),'')

    def test_legacy_unchanged(self):
        s=old.load(GUIDE)
        for k in old.RULES:
            self.assertEqual(old.resolve(s,*k)['old_text'].encode(),s[k[1]])
