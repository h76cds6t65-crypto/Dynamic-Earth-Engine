import base64
import copy
import hashlib
import tempfile
import unittest
import zlib
from pathlib import Path

import m1_overlay_restore as m

BASE='1'*40; HEAD='2'*40


def pin(name, raw, kind='added'):
    return {'path':name,'size':len(raw),'blob':m.git_blob(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':kind}


def row(p,raw,compress=True):
    if compress:
        c=zlib.compressobj(wbits=-15); data=c.compress(raw)+c.flush()
    else:
        data=raw
    return {'path':p['path'],'size':p['size'],'blob':p['blob'],'codec':'deflate-raw-base64' if compress else 'base64','data':[base64.b64encode(data).decode()]}


class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.a=b'hello'*200; self.b=b'world'
        self.pa=pin('tools/a.py',self.a); self.pb=pin('docs/b.md',self.b)
        self.inventory={'schema':1,'base':BASE,'parent':HEAD,'original20':[self.pa],'subsequent':[self.pb,{'path':'SHA256SUMS.txt','kind':'changed'}]}
        self.ca={'schema':1,'ref':BASE,'files':[row(self.pa,self.a)]}
        self.cb={'schema':1,'ref':HEAD,'files':[row(self.pb,self.b,False)]}

    def tearDown(self): self.tmp.cleanup()

    def test_full_restore(self):
        d=self.root/'out'; r=m.restore(self.inventory,[self.ca,self.cb],d)
        self.assertEqual((r['status'],r['restored']),('OVERLAY_PAYLOAD_RESTORED',2))
        self.assertEqual((d/'tools/a.py').read_bytes(),self.a); self.assertEqual((d/'docs/b.md').read_bytes(),self.b)
        self.assertFalse((d/'SHA256SUMS.txt').exists())

    def test_explicit_partial_and_resume(self):
        d=self.root/'partial'
        with self.assertRaisesRegex(ValueError,'missing required'):m.restore(self.inventory,[self.ca],d)
        self.assertFalse(d.exists()); r=m.restore(self.inventory,[self.ca],d,allow_partial=True)
        self.assertEqual(r['missing'],['docs/b.md']); self.assertEqual(r['status'],'PARTIAL_OVERLAY_RESTORED')
        complete=self.root/'complete'; r=m.restore(self.inventory,[self.ca,self.cb],complete)
        self.assertEqual(r['restored'],2); self.assertEqual((d/'tools/a.py').read_bytes(),self.a)

    def test_corruption_and_ref(self):
        for field,value in [('blob','0'*40),('data',['!!!!']),('size',1),('codec','other')]:
            c=copy.deepcopy(self.ca); c['files'][0][field]=value
            with self.subTest(field=field), self.assertRaises((ValueError,zlib.error)):m.restore(self.inventory,[c,self.cb],self.root/'bad')
        c=copy.deepcopy(self.ca); c['ref']=HEAD
        with self.assertRaisesRegex(ValueError,'ref mismatch'):m.restore(self.inventory,[c,self.cb],self.root/'bad')
        self.assertFalse((self.root/'bad').exists())

    def test_compressed_trailing_and_truncated(self):
        for transform in [lambda b:b+b'x',lambda b:b[:-1]]:
            c=copy.deepcopy(self.ca); x=c['files'][0]; x['data']=[base64.b64encode(transform(base64.b64decode(x['data'][0]))).decode()]
            with self.assertRaises((ValueError,zlib.error)):m.restore(self.inventory,[c,self.cb],self.root/'bad')
        self.assertFalse((self.root/'bad').exists())

    def test_oversize_decompression(self):
        p=pin('tools/a.py',b'x'); i=copy.deepcopy(self.inventory); i['original20']=[p]
        c=copy.deepcopy(self.ca); x=c['files'][0]; x.update(size=p['size'],blob=p['blob'])
        with self.assertRaisesRegex(ValueError,'oversized'):m.restore(i,[c,self.cb],self.root/'bad')

    def test_sha256_and_existing_destination(self):
        i=copy.deepcopy(self.inventory); i['original20'][0]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'SHA256'):m.restore(i,[self.ca,self.cb],self.root/'bad')
        d=self.root/'out'; d.mkdir(); (d/'keep').write_text('unchanged')
        with self.assertRaisesRegex(ValueError,'destination exists'):m.restore(self.inventory,[self.ca,self.cb],d)
        self.assertEqual((d/'keep').read_text(),'unchanged')

    def test_paths_and_duplicates(self):
        for name in ['../bad','/bad','a\\b','SHA256SUMS.txt','TOOLS/A.PY','tools/a.py/child']:
            i=copy.deepcopy(self.inventory); i['subsequent'][0]['path']=name
            with self.subTest(name=name), self.assertRaises(ValueError):m.expected_pins(i)
        c=copy.deepcopy(self.ca); c['files']*=2
        with self.assertRaisesRegex(ValueError,'duplicate'):m.restore(self.inventory,[c,self.cb],self.root/'bad')
        r=m.restore(self.inventory,[self.ca,self.ca,self.cb],self.root/'ok'); self.assertEqual(r['duplicate_reuses'],1)

    def test_duplicate_json(self):
        import json
        with self.assertRaisesRegex(ValueError,'duplicate JSON'):json.loads('{"a":1,"a":2}',object_pairs_hook=m.unique_json)


if __name__=='__main__':unittest.main()
