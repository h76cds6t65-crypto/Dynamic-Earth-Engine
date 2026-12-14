import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from m1_overlay_batch_restore import restore, sha, git_blob

BASE='1'*40; HEAD='2'*40


def zip_bytes(items):
    s=io.BytesIO()
    with ZipFile(s,'w') as z:
        for name, data in items:
            z.writestr(name,data)
    return s.getvalue()


class BatchRestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.data={'docs/a.md':b'alpha','tools/b.js':b'beta'}
        def pin(name):
            raw=self.data[name]
            return {'path':name,'size':len(raw),'blob':git_blob(raw),'sha256':sha(raw),'kind':'added'}
        self.inv={'schema':1,'base':BASE,'parent':HEAD,'original20':[pin('docs/a.md')], 'subsequent':[pin('tools/b.js')]}
        self.pin=git_blob(json.dumps(self.inv).encode())
        self.dest=self.root/'out'; self.artifact=self.root/'outer.zip'

    def tearDown(self): self.tmp.cleanup()

    def make(self, inv=None, payload=None, extra=(), outer_extra=()):
        i=self.inv if inv is None else inv; data=self.data if payload is None else payload
        items=[('inventory.json',json.dumps(i).encode())]+[('payload/'+n,v) for n,v in data.items()]+list(extra)
        outer=zip_bytes([('public-overlay.zip',zip_bytes(items))]+list(outer_extra)); self.artifact.write_bytes(outer)
        return sha(outer)

    def test_full_and_overlap(self):
        old=self.root/'old'; (old/'docs').mkdir(parents=True); (old/'docs/a.md').write_bytes(b'alpha')
        r=restore(self.artifact,self.dest,self.make(),self.pin,[old])
        self.assertEqual((r['restored'],r['prior_matches']),(2,[[0,'docs/a.md']]))
        self.assertEqual((self.dest/'tools/b.js').read_bytes(),b'beta')
        self.assertEqual((old/'docs/a.md').read_bytes(),b'alpha')

    def test_outer_hash(self):
        self.make()
        with self.assertRaisesRegex(ValueError,'outer SHA256'):restore(self.artifact,self.dest,'0'*64,self.pin)
        self.assertFalse(self.dest.exists())

    def test_inventory_pin(self):
        i=copy.deepcopy(self.inv); i['parent']='3'*40
        with self.assertRaisesRegex(ValueError,'inventory blob'):restore(self.artifact,self.dest,self.make(inv=i),self.pin)
        self.assertFalse(self.dest.exists())

    def test_payload_corruption(self):
        for changed in [b'ALPHA',b'a']:
            data=dict(self.data); data['docs/a.md']=changed
            with self.assertRaisesRegex(ValueError,'member (blob|size)'):restore(self.artifact,self.dest,self.make(payload=data),self.pin)
            self.assertFalse(self.dest.exists())

    def test_missing_and_extra(self):
        for data in [{'docs/a.md':b'alpha'},{**self.data,'../bad':b'x'}]:
            with self.assertRaisesRegex(ValueError,'inner inventory'):restore(self.artifact,self.dest,self.make(payload=data),self.pin)
            self.assertFalse(self.dest.exists())
        with self.assertRaisesRegex(ValueError,'outer inventory'):restore(self.artifact,self.dest,self.make(outer_extra=[('extra',b'x')]),self.pin)

    def test_duplicate(self):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',UserWarning)
            digest=self.make(extra=[('payload/docs/a.md',b'alpha')])
        with self.assertRaisesRegex(ValueError,'duplicate ZIP'):restore(self.artifact,self.dest,digest,self.pin)
        self.assertFalse(self.dest.exists())

    def test_prior_conflict(self):
        old=self.root/'old'; (old/'docs').mkdir(parents=True); p=old/'docs/a.md'; p.write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError,'prior conflict'):restore(self.artifact,self.dest,self.make(),self.pin,[old])
        self.assertEqual(p.read_bytes(),b'wrong'); self.assertFalse(self.dest.exists())

    def test_no_overwrite(self):
        self.dest.mkdir(); (self.dest/'keep').write_bytes(b'x')
        with self.assertRaisesRegex(ValueError,'destination exists'):restore(self.artifact,self.dest,self.make(),self.pin)
        self.assertEqual((self.dest/'keep').read_bytes(),b'x')


if __name__=='__main__':unittest.main()
