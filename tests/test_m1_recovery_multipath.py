import copy
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import m1_recovery_multipath as m


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fixture(root):
    root.mkdir(); pins = []; merged = b''
    for i, data in enumerate([b'base', b'cumulative', b'delta']):
        path = root / f'a{i}.zip'; payload = f'd{i}/file.txt'
        raw = f'{sha(data)}  {payload}\n'.encode()
        with ZipFile(path, 'w') as z:
            z.writestr(payload, data); z.writestr('SHA256SUMS.txt', raw)
            if i == 2:
                z.writestr('DELTA_RESTORE.json', json.dumps(dict(parent_archive=pins[1]['name'], parent_sha256=pins[1]['sha256'], parent_checks=1, added_checks=1, merged_checks=2, merged_manifest_sha256=sha(merged+raw))))
        if i:
            merged += raw
        pin = dict(name=path.name, bytes=path.stat().st_size, sha256=sha(path.read_bytes()), checks=1, kind=['base','cumulative','delta'][i])
        if i == 2:
            pin['merged'] = sha(merged)
        pins.append(pin)
    return dict(schema=1, archive_count=3, pins=pins)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.good = self.root/'good'; self.plan = fixture(self.good); self.cache = self.root/'cache'

    def tearDown(self):
        self.temp.cleanup()

    def test_fallback_and_resume(self):
        bad = self.root/'bad'; bad.mkdir(); (bad/'a0.zip').write_bytes(b'wrong')
        r = m.acquire(self.plan,self.cache,[bad,self.good]); self.assertEqual(r['verified'],3)
        self.assertEqual(r['copied_bytes'],sum(p['bytes'] for p in self.plan['pins']))
        self.assertIn(['a0.zip','mirror-0','ValueError'],r['events'])
        s = m.acquire(self.plan,self.cache,[]); self.assertEqual((s['cache_hits'],s['copied_bytes']),(3,0))
        self.assertEqual((bad/'a0.zip').read_bytes(),b'wrong')
        self.assertFalse(list(self.cache.glob('.partial-*')))

    def test_partial_resume(self):
        stage = self.root/'stage'; stage.mkdir(); (stage/'a0.zip').write_bytes((self.good/'a0.zip').read_bytes())
        a = m.acquire(self.plan,self.cache,[stage]); self.assertEqual((a['status'],a['verified']),('BLOCKED',1))
        b = m.acquire(self.plan,self.cache,[self.good]); self.assertEqual((b['status'],b['cache_hits']),('ACQUIRED',1))
        self.assertEqual(b['copied_bytes'],sum(p['bytes'] for p in self.plan['pins'][1:]))

    def test_cache_conflict_preserved(self):
        self.cache.mkdir(); p=self.cache/'a0.zip'; p.write_bytes(b'wrong')
        r=m.acquire(self.plan,self.cache,[self.good]); self.assertEqual(r['status'],'BLOCKED'); self.assertEqual(r['failed'],['a0.zip'])
        self.assertEqual(p.read_bytes(),b'wrong'); self.assertIn(['a0.zip','cache','CONFLICT_PRESERVED'],r['events'])

    def test_remote_retry_and_offline(self):
        calls=[]
        class Broken(io.BytesIO):
            def read(self,n):
                raise OSError('interruption')
        def remote(base,name,timeout):
            calls.append(name)
            if calls.count(name)==1:
                return Broken(b'partial')
            return (self.good/name).open('rb')
        a=m.acquire(self.plan,self.cache,[],https_bases=['https://example.invalid'],remote=remote)
        self.assertEqual(a['status'],'BLOCKED'); self.assertEqual(calls,[])
        b=m.acquire(self.plan,self.cache,[],online=True,https_bases=['https://example.invalid'],remote=remote)
        self.assertEqual((b['verified'],len(calls)),(3,6)); self.assertFalse(list(self.cache.glob('.partial-*')))

    def test_retry_limit(self):
        calls=[]
        def fail(base,name,timeout):
            calls.append(name); raise OSError('DNS')
        a=m.acquire(self.plan,self.cache,[],online=True,https_bases=['https://example.invalid'],remote=fail)
        self.assertEqual((a['verified'],len(calls)),(0,6)); self.assertEqual(list(self.cache.iterdir()),[])

    def test_invalid_plan(self):
        for change in [lambda p:p.update(archive_count=4),lambda p:p['pins'][0].update(name='../escape.zip'),lambda p:p['pins'][1].update(name='A0.ZIP'),lambda p:p['pins'][1].update(sha256='wrong'),lambda p:p['pins'][2].update(kind='base')]:
            p=copy.deepcopy(self.plan); change(p)
            with self.subTest(p=p), self.assertRaises(ValueError):m.valid_plan(p)

    def test_restore_and_refuse_existing(self):
        m.acquire(self.plan,self.cache,[self.good]); dest=self.root/'restored'
        report=m.restore(self.plan,self.cache,dest); self.assertEqual(report['files'],3)
        self.assertEqual((dest/'d0/file.txt').read_bytes(),b'base')
        with self.assertRaisesRegex(ValueError,'destination exists'):m.restore(self.plan,self.cache,dest)
        self.assertEqual((dest/'d2/file.txt').read_bytes(),b'delta')

    def test_corrupt_inner_and_merged_pin(self):
        m.acquire(self.plan,self.cache,[self.good]); p=copy.deepcopy(self.plan); p['pins'][2]['merged']='0'*64
        dest=self.root/'failed'
        with self.assertRaisesRegex(ValueError,'external merged pin'):m.restore(p,self.cache,dest)
        self.assertFalse(dest.exists())
        f=self.cache/'a0.zip'
        with ZipFile(f,'w') as z:
            z.writestr('d0/file.txt',b'changed'); z.writestr('SHA256SUMS.txt',f'{sha(b"base")}  d0/file.txt\n')
        p=copy.deepcopy(self.plan); p['pins'][0].update(bytes=f.stat().st_size,sha256=sha(f.read_bytes()))
        with self.assertRaisesRegex(ValueError,'inner digest'):m.restore(p,self.cache,dest)
        self.assertFalse(dest.exists())

    def test_unknown_legacy_omission(self):
        m.acquire(self.plan,self.cache,[self.good]); f=self.cache/'a2.zip'
        with ZipFile(f) as z: raw=z.read('SHA256SUMS.txt'); data=z.read('d2/file.txt'); meta=json.loads(z.read('DELTA_RESTORE.json'))
        meta.pop('added_checks')
        with ZipFile(f,'w') as z:
            z.writestr('d2/file.txt',data); z.writestr('SHA256SUMS.txt',raw); z.writestr('DELTA_RESTORE.json',json.dumps(meta))
        p=copy.deepcopy(self.plan); p['pins'][2].update(bytes=f.stat().st_size,sha256=sha(f.read_bytes()))
        with self.assertRaisesRegex(ValueError,'delta metadata'):m.verify_chain(p,self.cache)


if __name__=='__main__':
    unittest.main()
