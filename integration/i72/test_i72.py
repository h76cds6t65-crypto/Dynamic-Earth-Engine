"""Fail-closed controls for recovery, performance patches and physical replay."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import random
import sqlite3
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import stream_pages as pages
import exact_writer
from audit_ranges import check_bindings, copy_rows
from resume import environment, parent_pin, model_for, model_args


class Temp(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)


class PageTests(Temp):
    def setUp(self):
        super().setUp()
        self.base = self.d/'base'
        self.end = self.d/'end'
        self.dest = self.d/'out'
        self.z = self.d/'patch'
        self.base.write_bytes(b'a'*4096+b'b'*4096+b'c'*4096)
        self.end.write_bytes(b'a'*4096+b'd'*4096+b'c'*4096+b'e'*4096)
        self.meta = pages.pack(self.base,self.end,self.z)
        self.expected = dict(db_bytes=self.end.stat().st_size, db_sha256=pages.sha(self.end),
                             factor=4, parent_sha256=pages.sha(self.base))

    def restore(self):
        return pages.restore(self.base,self.z,self.meta,self.expected,self.dest)

    def reject(self):
        with self.assertRaises(ValueError):
            self.restore()
        self.assertFalse(self.dest.exists())

    def test_legacy_raw_and_round_trip(self):
        from m1_coast_page_delta import pack
        raw, count = pack(self.base.read_bytes(),self.end.read_bytes())
        self.assertEqual(pages.Zstd().decode(self.z.read_bytes(), count), raw)
        self.assertEqual(self.restore(), pages.sha(self.end))
        self.assertEqual(self.dest.read_bytes(),self.end.read_bytes())
        with self.assertRaises(ValueError):
            self.restore()
        self.assertEqual(self.dest.read_bytes(),self.end.read_bytes())

    def test_multi_frame(self):
        with patch.object(pages, 'FRAME_RECORDS', 1):
            self.z = self.d/'multi'
            self.meta = pages.pack(self.base,self.end,self.z)
            self.assertEqual(len(self.meta['frames']), 2)
            self.restore()
            self.assertEqual(self.dest.read_bytes(),self.end.read_bytes())

    def test_duplicate_page_even_if_rehashed(self):
        raw = (struct.pack('>I',1)+b'd'*4096)*2
        data = pages.Zstd().encode(raw)
        self.z.write_bytes(data)
        self.meta.update(stored_bytes=len(data), frames=[[len(data),2]],
                         stored_sha256=pages.sha(self.z),patch_sha256=sha256(raw).hexdigest())
        with self.assertRaisesRegex(ValueError, 'page order'):
            self.restore()
        self.assertFalse(self.dest.exists())

    def test_bad_or_excessive_frame(self):
        b = self.z.read_bytes()
        codec = pages.Zstd()
        for data,count in ((b[:-1],2),(b+b,2),(b,1),(b,4097),(b,True)):
            with self.assertRaises(ValueError):
                codec.decode(data,count)

    def test_invalid_and_excessive_targets(self):
        for value in (0,-1,True,4097,pages.MAX_DB+4096):
            self.meta['target_bytes'] = value
            self.expected['db_bytes'] = value
            self.reject()

    def test_changed_patch(self):
        self.z.write_bytes(self.z.read_bytes()[:-1])
        self.reject()

    def test_corrupt_base(self):
        self.base.write_bytes(b'f'*self.base.stat().st_size)
        self.reject()

    def test_unsettled_base(self):
        (self.d/'base-wal').touch()
        self.reject()

    def test_wrong_result_even_if_metadata_agrees(self):
        self.expected['db_sha256'] = self.meta['target_sha256'] = '0'*64
        self.reject()

    def test_structure_failure_prevents_publication(self):
        with self.assertRaises(ValueError):
            pages.restore(self.base,self.z,self.meta,self.expected,self.dest,lambda *args: {})
        self.assertFalse(self.dest.exists())


class Replay(Temp):
    def setUp(self):
        super().setUp()
        raw = ['genesis','a','b','c']
        self.rows = [(n,sha256(s.encode()).hexdigest(),s) for n,s in enumerate(raw)]
        self.head = [3,0,3000000,self.rows[-1][1]]
        self.parts = [dict(factor=2,lo=i,hi=j,opening=self.rows[i-1][1],closing=self.rows[j][1],
                           hashes=[row[1] for row in self.rows[i-1:j+1]]) for i,j in ((1,2),(3,3))]

    def test_complete_binding(self):
        check_bindings(self.parts, iter(self.rows), 2, self.head)

    def test_wrong_or_missing_range(self):
        for key,value in [('lo',2),('hi',4),('opening','bad'),('closing','bad'),('factor',4)]:
            parts = deepcopy(self.parts)
            parts[1][key] = value
            with self.assertRaises(ValueError):
                check_bindings(parts, iter(self.rows), 2, self.head)

    def test_bad_middle_digest_and_extra_rows(self):
        a,b,c,d = self.rows
        for rows in ([a,b,c], [a,b,c,d,d], [a,(1,b[1],'tamper'),c,d], [a,c,b,d]):
            with self.assertRaises(ValueError):
                check_bindings(self.parts, iter(rows), 2, self.head)

    def test_exclude_uncommitted_rows(self):
        p = self.d/'live'
        db = sqlite3.connect(p)
        self.addCleanup(db.close)
        db.execute('CREATE TABLE epoch_events(seq INTEGER PRIMARY KEY,hash TEXT,body TEXT)')
        db.executemany('INSERT INTO epoch_events VALUES(?,?,?)',self.rows[:3])
        db.commit()
        db.execute('INSERT INTO epoch_events VALUES(?,?,?)',self.rows[3])
        with self.assertRaises(ValueError):
            copy_rows(p, self.d/'bad', 1,3)
        self.assertFalse((self.d/'bad').exists())
        self.assertEqual(copy_rows(p, self.d/'ok', 1,2), self.parts[0]['hashes'])
        db.rollback()

    def test_wrong_runtime(self):
        with patch('resume.subprocess.check_output', return_value='v24.24.0\n'):
            with self.assertRaisesRegex(ValueError,'Node runtime'):
                environment()

    def test_unqualified_parent(self):
        p = self.d/'bad'
        p.write_bytes(b'unverified')
        with self.assertRaises(ValueError):
            parent_pin(p, 4)


class Writer(TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        root = Path(os.environ['M1_ROOT']).resolve()
        cls.model = model_for(model_args(root, 2))

    def test_material_order_and_mass(self):
        import layered
        r = random.Random(72)
        for _ in range(1000):
            all_layers = tuple((r.randrange(3),F(r.randrange(1,100),r.randrange(1,60)))
                               for i in range(r.randrange(40)))
            n = r.randrange(len(all_layers)+1)
            a,b = all_layers[:n],all_layers[n:]
            out = layered.mass(a)*F(r.randrange(6),5)
            inc = F(r.randrange(30),11)
            target = F(r.randrange(100),3)
            self.assertEqual(exact_writer.move(a,b,out,inc,target), layered.layers(a,b,out,inc,target))
        with self.assertRaises(ValueError):
            exact_writer.move((),(),F(1),F(0),F(0))

    def test_canonical_fraction_parity(self):
        from src.r02_epoch_physics import fraction
        new = exact_writer.decode(fraction)
        r = random.Random(172)
        for _ in range(1000):
            v = F(r.randrange(-2**120,2**120),r.randrange(1,2**100))
            pair = [hex(v.numerator),hex(v.denominator)]
            self.assertEqual(new(pair),fraction(pair))
        for bad in (['0X1','0x2'],['0x1','-0x2'],['0x2','0x4'],['0x1','0x0'],
                    ['0x0','0x2'],['0x1','0x1',0],['0x01','0x1'],[True,1],None):
            for fn in (fraction,new):
                with self.assertRaises((ValueError,TypeError,ZeroDivisionError)):
                    fn(bad)

    def test_worker_cleanup(self):
        import layered
        ns = type(self.model).__call__.__globals__
        before = layered.fraction, ns['layers'], ns['mass'], ns['geometry']
        with self.assertRaises(ArithmeticError):
            with exact_writer.accelerated(self.model):
                raise ArithmeticError('injected')
        self.assertEqual(before, (layered.fraction, ns['layers'], ns['mass'], ns['geometry']))


if __name__ == '__main__':
    main()
