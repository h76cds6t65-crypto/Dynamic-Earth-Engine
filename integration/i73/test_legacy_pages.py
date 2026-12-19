import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from legacy_pages import PAGE, apply, digest


class Pages(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base,self.patch,self.out = (Path(tmp.name)/n for n in ('parent','patch','output'))
        self.base.write_bytes(b'A'*PAGE+b'B'*PAGE)

    def restore(self,ids,want,**kw):
        self.patch.write_bytes(b''.join(i.to_bytes(4,'big')+b'C'*PAGE for i in ids))
        meta = dict(base_sha256=digest(self.base),target_sha256=hashlib.sha256(want).hexdigest(),
                    base_bytes=2*PAGE,target_bytes=len(want),blocks=len(ids),patch_sha256=digest(self.patch))
        meta.update(kw)
        expected = dict(parent_sha256=digest(self.base),db_sha256=hashlib.sha256(want).hexdigest(),
                        db_bytes=len(want))
        def check(a,b,r):
            self.assertEqual(b.read_bytes(),want)
            self.assertEqual(digest(a),r['parent_sha256'])
            return True
        return apply(self.base,self.patch,meta,expected,self.out,check)

    def test_sparse_extension(self):
        want = b'C'*PAGE+b'B'*PAGE+bytes(PAGE)+b'C'*PAGE+bytes(PAGE)
        self.assertTrue(self.restore([0,3],want))
        with self.assertRaises(ValueError):
            self.restore([0,3],want)
        self.assertEqual(self.out.read_bytes(),want)

    def test_truncate(self):
        self.assertTrue(self.restore([],b'A'*PAGE))

    def test_bad_page_or_pin(self):
        for ids in ([1,1],[1,0],[2],[],[1]):
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                self.restore(ids,b'C'*(2*PAGE))
        for key in ('patch_sha256','base_sha256','target_sha256'):
            with self.assertRaises(ValueError):
                self.restore([0],b'C'*PAGE,**{key:'0'*64})
        self.assertFalse(self.out.exists())

    def test_unsettled(self):
        Path(str(self.out)+'-wal').touch()
        with self.assertRaises(ValueError):
            self.restore([0],b'C'*PAGE)
        self.assertFalse(self.out.exists())


if __name__=='__main__':
    unittest.main(verbosity=2)
