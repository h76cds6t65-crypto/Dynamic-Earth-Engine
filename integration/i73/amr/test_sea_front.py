# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Real geometry, event identity, untampered restart and negative controls."""
from contextlib import closing,redirect_stdout
import io
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from sea_front import SeaFront,inherit,outward_normal
from front import contacts
from run_front import DB,batch
from run_sea_front import verify
from run_basin import LocalBasin,MS
from paired_sea import paired,Bridge
from sea_accounts import scan
from follow_basin import follow

ROOT = Path(os.environ['M1_ROOT']).resolve()
front = SeaFront(ROOT,1,cached=True)
from src.r02_epoch_ledger import token,pin
from session_ledger import SessionLedger


def start(d,model,is_front):
    d.mkdir()
    with Bridge(ROOT).installed(),closing(SessionLedger(
            d/(DB if is_front else 'basin.sqlite'),model.initial,model)) as l:
        h = token(l.genesis())
        return batch(l,h,1) if is_front else l.advance_many(h,1,MS)


class TestCoast(unittest.TestCase):
    def test_real_radial_shore_and_heterogeneous_merge_refusal(self):
        old = front.initial
        kind,q,_,_ = front.plan(old)
        new,_ = front(old,kind,q)
        base = front.coast.current(old).grid
        patch = front.coast.current(new)
        grid = patch.grid
        radial = [(fi,i,j,f) for fi,(i,j,_,f) in enumerate(grid.mesh.faces)
                  if j is not None and f.nx and f.ny]
        self.assertTrue(radial)
        for fi,i,j,f in radial:
            nx,ny = outward_normal(grid,fi)
            self.assertGreater(nx*f.nx+ny*f.ny,0)
            self.assertAlmostEqual(nx*f.ny,ny*f.nx)
        wet = {patch.keys[i]}
        with self.assertRaisesRegex(ValueError,'nonuniform coastline'):
            inherit(grid,base,wet)
        view = patch.support(frozenset(wet))
        x = [[0,0,0,0] for _ in patch.keys]
        with self.assertRaisesRegex(ValueError,'shore normal'):
            contacts(view,x)
        self.assertTrue(contacts(view,x,oriented=outward_normal)[0])
        with self.assertRaises(ValueError):
            front(new,kind,dict(q,opening=pin(new)))

    def test_interleaved_restart_and_replay(self):
        with TemporaryDirectory() as d,redirect_stdout(io.StringIO()):
            a = Path(d)/'a'
            h = start(a,front,True)
            proof,trust = paired(ROOT,a,1,h,front=True,stop=2)
            self.assertEqual(list(verify(ROOT,a,trust)['head']),proof['head'])
            self.assertEqual(scan(ROOT,a,trust)['counts']['microsteps'],4)
            f = Path(d)/'pin'
            f.write_text(trust)
            self.assertEqual(list(follow(ROOT,a,1,f,front=True)['head']),proof['head'])
            with self.assertRaises(ValueError):
                paired(ROOT,a,1,h,front=True,stop=3)
            with self.assertRaises(ValueError):
                scan(ROOT,a,'0'*64)

    def test_prefix_tamper_and_stale_pin(self):
        with TemporaryDirectory() as d,redirect_stdout(io.StringIO()):
            a = Path(d)/'a'
            h = start(a,LocalBasin(ROOT,1,cached=True),False)
            with self.assertRaisesRegex(ValueError,'external head mismatch'):
                paired(ROOT,a,1,(*h[:3],'0'*64),stop=2)
            with closing(sqlite3.connect(a/'basin.sqlite')) as db:
                db.execute("update epoch_events set body=body||' ' where seq=1")
                db.commit()
            with self.assertRaisesRegex(ValueError,'source row'):
                paired(ROOT,a,1,h,stop=2)
            self.assertFalse((a/'writer.json').exists())


if __name__=='__main__':
    unittest.main(verbosity=2)
