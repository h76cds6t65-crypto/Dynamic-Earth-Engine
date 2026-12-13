import hashlib, json, tempfile, unittest, warnings, stat
from pathlib import Path
from zipfile import ZipFile, ZipInfo
from tools.audit_m0r236_chain import verify

H=lambda b:hashlib.sha256(b).hexdigest()
def manifest(rows): return ''.join(H(v)+'  '+k+'\n' for k,v in rows).encode()
class Chain(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.base=[('a',b'a')];self.cum=[('b',b'b')];self.delta=[('c',b'c')]
    def make(self, fault=None):
        pins=[];m=manifest(self.cum);d=manifest(self.delta)
        meta=dict(parent_archive='cum.zip',parent_sha256='',parent_checks=1,added_checks=1,merged_checks=2,merged_manifest_sha256=H(m+d))
        for i,(name,kind,rows) in enumerate([('base.zip','base',self.base),('cum.zip','cumulative',self.cum),('delta.zip','delta',self.delta)]):
            raw=manifest(rows)
            if i==2:
                meta['parent_sha256']=pins[1]['sha256']
                if fault=='parent':meta['parent_sha256']='0'*64
                if fault=='merged':meta['merged_manifest_sha256']='0'*64
                if fault=='duprow':raw+=raw
            with ZipFile(self.root/name,'w') as z:
                z.writestr('SHA256SUMS.txt',raw)
                if i==2:z.writestr('DELTA_RESTORE.json',json.dumps(meta))
                for n,v in rows:
                    if i==2 and fault=='missing':continue
                    if i==2 and fault=='tamper':v=b'bad'
                    if i==2 and fault=='symlink':
                        info=ZipInfo(n);info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(info,v)
                    else:z.writestr(n,v)
                if i==2 and fault=='extra':z.writestr('extra',b'x')
                if i==2 and fault=='traversal':z.writestr('../out',b'x')
                if i==2 and fault=='dupzip':
                    with warnings.catch_warnings():warnings.simplefilter('ignore');z.writestr(rows[0][0],b'x')
            b=(self.root/name).read_bytes();pins.append(dict(name=name,kind=kind,bytes=len(b),sha256=H(b),checks=len(rows),**({'merged':H(m+d)} if i==2 else {})))
        return pins
    def test_good(self):
        p=self.make();a=verify(self.root,p);self.assertEqual(a,verify(self.root,p,streaming=True));self.assertEqual(len(a['entries']),3)
    def test_faults(self):
        for fault in ['missing','tamper','symlink','extra','traversal','dupzip','duprow','parent','merged']:
            with self.subTest(fault=fault):
                p=self.make(fault)
                with self.assertRaises(ValueError):verify(self.root,p)
    def test_outer(self):
        for key,val in [('sha256','0'*64),('bytes',0),('merged','0'*64)]:
            with self.subTest(key=key):
                p=self.make();p[-1][key]=val
                with self.assertRaises(ValueError):verify(self.root,p)
    def test_collisions(self):
        for n in ['a','b','a/child']:
            with self.subTest(n=n):
                self.delta=[(n,b'c')];p=self.make()
                with self.assertRaises(ValueError):verify(self.root,p)
    def test_order(self):
        p=self.make()
        with self.assertRaises(ValueError):verify(self.root,[p[1],p[0],p[2]])
        (self.root/p[-1]['name']).unlink()
        with self.assertRaises(ValueError):verify(self.root,p)
