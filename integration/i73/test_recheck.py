"""Reject stale proof index, range loss and tampered prefix bytes."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from recheck import document,verify_parts
from resume import sha


class Evidence(unittest.TestCase):
    def test_index(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'index.json'
            p.write_text('{"test":true}')
            trusted = sha(p)
            self.assertTrue(document(p,trusted)['test'])
            p.write_text('{"test":false}')
            with self.assertRaises(ValueError):
                document(p,trusted)

    def test_range(self):
        from hashlib import sha256
        rows = [(n,sha256(str(n).encode()).hexdigest(),str(n)) for n in range(3)]
        h = [x[1] for x in rows]
        part = dict(factor=1,lo=1,hi=2,opening=h[0],closing=h[2],hashes=h,tick=2,audits=2,
                    dt_counts={'1':2},max_cfl=0,export_ng='0',carbon_export_ng=0,windows={},
                    gross={k:'0' for k in 'EDBT'},final_carbon=0,final_export='0')
        result = dict(head=[2,0,2,h[2]],tick_ns=2,receipt_audits=2,dt_counts={'1':2},max_cfl=0,
                      export_ng='0',carbon_export_ng=0,windows={},receipt_inventory_residual_exact=0,ranges=1)
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('create table epoch_events(seq integer primary key, hash text, body text)')
            db.executemany('insert into epoch_events values(?,?,?)',rows)
            self.assertEqual(verify_parts(db,[part],1,result),2)
            for parts in ([],[part,part],[dict(part,hashes=[h[0],'bad',h[2]])]):
                with self.assertRaises(ValueError):
                    verify_parts(db,parts,1,result)
            with self.assertRaises(ValueError):
                verify_parts(db,[part],1,dict(result,max_cfl=1))
            db.execute("update epoch_events set body='broken' where seq=1")
            with self.assertRaises(ValueError):
                verify_parts(db,[part],1,result)


if __name__=='__main__':
    unittest.main(verbosity=2)
