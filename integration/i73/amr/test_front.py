# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Small real Fan8 transitions and failure injection. No historical world writes."""
from contextlib import closing, redirect_stdout
from copy import deepcopy
import io
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from front import Front,NS,CoastalAMR
from clock_front import ClockFront,check_tree
from run_front import DB,produce,extend,verify,sha,batch
from worker import Bridge

ROOT = Path(os.environ['M1_ROOT']).resolve()
model = Front(ROOT,1)
from src.r02_epoch_ledger import pin,token,canonical
from session_ledger import SessionLedger


def opening(m):
    k,q,_,_ = m.plan(m.initial)
    return m(m.initial,k,q)[0]


def inject(path,phase):
    with Bridge(ROOT).installed(),closing(SessionLedger(path,model.initial,model)) as l:
        batch(l,token(l.genesis()),2,crash=phase)


class Selection(unittest.TestCase):
    def test_no_skipping_or_duplicate(self):
        s = model.initial
        k,q,_,decision = model.plan(s)
        self.assertEqual((k,len(q['mask'])),('remap',5))
        self.assertEqual(q['mask'],decision['marked'])
        for kind,bad in [('advance',dict(opening=pin(s),dt_ns=NS)),
                         (k,dict(q,mask=q['mask'][1:])),(k,dict(q,opening='old'))]:
            with self.assertRaises(ValueError):
                model(s,kind,bad)
        pending = opening(model)
        self.assertTrue(pending['pending'])
        with self.assertRaises(ValueError):
            model(pending,k,dict(q,opening=pin(pending)))

    def test_actual_release_and_reentry(self):
        s = model.initial
        changes = []
        with Bridge(ROOT).installed():
            while s['tick']<12*NS:
                k,q,_,r = model.plan(s)
                if k=='remap':
                    changes.append((s['tick']//NS,len(q['mask']),len(r['accepted'])))
                s,_ = model(s,k,q)
        self.assertEqual(changes,[(0,5,0),(1,3,2),(11,5,0)])
        self.assertFalse(s['pending'])

    def test_rejected_trial_matches_two_fresh_halves(self):
        m = ClockFront(ROOT,1)
        s = opening(m)
        k,q,inner,_ = m.plan(s)
        original = CoastalAMR.__call__
        def reject(obj,state,kind,req):
            value = original(obj,state,kind,req)
            if req['dt_ns']==NS:
                raise ValueError('CFL')
            return value
        with Bridge(ROOT).installed():
            before = pin(s)
            with patch.object(CoastalAMR,'__call__',reject):
                new,r = m(s,k,q)
            self.assertEqual(pin(s),before)
            self.assertEqual(r['rejected'],[[0,NS,'CFL']])
            self.assertEqual(len(check_tree(0,r)),2)
            for paid in r['windows']:
                inner,receipt = original(m.coast,inner,k,dict(opening=pin(inner),dt_ns=NS//2))
                self.assertEqual(canonical(receipt),canonical(paid))
            self.assertEqual({key:new[key] for key in inner},inner)
            bad = deepcopy(r)
            bad['windows'][1]['register']['interval_ns'][0] -= 1
            with self.assertRaises(ValueError):
                check_tree(0,bad)
            with self.assertRaises(ValueError):
                check_tree(0,dict(r,rejected=[]))

    def test_other_errors_are_fatal(self):
        m = ClockFront(ROOT,1)
        s = opening(m)
        k,q,_,_ = m.plan(s)
        with patch.object(CoastalAMR,'__call__',side_effect=ValueError('inventory')) as call:
            with self.assertRaisesRegex(ValueError,'inventory'):
                m(s,k,q)
            self.assertEqual(call.call_count,1)


class Persistence(unittest.TestCase):
    def test_restore_missing_or_bad_parts(self):
        from restore_front import restore_set
        from hashlib import sha256
        with TemporaryDirectory() as d:
            p = Path(d)
            part = p/'trial.zip.part001'
            rec = dict(name='trial.zip',parts=[dict(name=part.name,order=1,
                       size_bytes=4,sha256=sha256(b'data').hexdigest())])
            with self.assertRaisesRegex(ValueError,'part set'):
                restore_set(p,rec,p/'new')
            part.write_bytes(b'edit')
            with self.assertRaisesRegex(ValueError,'part001'):
                restore_set(p,rec,p/'new')
            rec['parts'][0]['order'] = 2
            with self.assertRaisesRegex(ValueError,'order'):
                restore_set(p,rec,p/'new')
            self.assertFalse((p/'new').exists())

    def test_crash_before_and_after(self):
        with TemporaryDirectory() as d:
            p = Path(d)/DB
            for phase,rc,count in [('before',81,1),('after',82,5)]:
                result = subprocess.run([sys.executable,__file__,phase,str(p)],timeout=60)
                self.assertEqual(result.returncode,rc)
                with closing(sqlite3.connect(p)) as db:
                    self.assertEqual(db.execute('select count(*) from epoch_events').fetchone()[0],count)
                with Bridge(ROOT).installed(),closing(SessionLedger(p,model.initial,model)) as l:
                    h = token(l._replay())
                    self.assertEqual(h[2],0 if phase=='before' else 2*NS)
                    if phase=='after':
                        with self.assertRaises(ValueError):
                            batch(l,token(l.genesis()),1)

    def test_sealed_extension_and_replay(self):
        with TemporaryDirectory() as d,redirect_stdout(io.StringIO()):
            a,b,c = [Path(d)/n for n in ('source','extended','plain')]
            w = produce(ROOT,a,1,1,dyadic=True,cached=True)
            trust = sha(a/'writer.json')
            e = extend(ROOT,a,trust,b,3,cached=True)
            reference = produce(ROOT,c,1,3,dyadic=True)
            self.assertEqual(e['head'],reference['head'])
            self.assertEqual(sha(a/DB),w['db_sha256'])
            self.assertEqual(verify(ROOT,b,sha(b/'writer.json'))['head'],list(e['head']))
            with self.assertRaises(FileExistsError):
                extend(ROOT,a,trust,b,3)
            with self.assertRaises(ValueError):
                extend(ROOT,a,trust,Path(d)/'bad',1)
            with self.assertRaises(ValueError):
                extend(ROOT,a,'0'*64,Path(d)/'bad',3)
            (a/(DB+'-wal')).touch()
            with self.assertRaisesRegex(ValueError,'sidecar'):
                extend(ROOT,a,trust,Path(d)/'bad',3)
            with (b/DB).open('ab') as f:
                f.write(b'x')
            with self.assertRaises(ValueError):
                verify(ROOT,b,sha(b/'writer.json'))


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('before','after'):
        inject(Path(sys.argv[2]),sys.argv[1])
    else:
        unittest.main(verbosity=2)
