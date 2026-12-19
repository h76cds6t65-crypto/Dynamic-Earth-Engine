"""Prescribed levels with the real I72 remap, original audit and fresh v1 DB."""
from fractions import Fraction as F
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compact import Compact, projection
from finite_window import load
from resume import sha

ROOT = Path(os.environ['M1_ROOT']).resolve()
coarse,_ = load(ROOT,1)
from levels import CompactLevel, ForcedLevel
from test_forced_level import request, checked, verify_remap, audit
from src.r02_epoch_ledger import Ledger, token, canonical


class TestLevels(unittest.TestCase):
    def cycle(self,f,high,peak):
        comp = Compact(ROOT,f) if f!=1 else coarse
        a = CompactLevel(comp,F(200))
        ref = ForcedLevel(Compact(ROOT,f).core,F(200))
        old,control = a.initial,ref.initial
        counts = [sum(comp.sea)]
        with TemporaryDirectory() as d:
            p = Path(d)/'cycle.sqlite'
            db = Ledger(p,a.initial,a)
            try:
                h = token(db.genesis())
                for mm in [None,high,None,0,None]:
                    kind,q = request(old,mm)
                    frozen = canonical(old)
                    new,r = a(old,kind,q)
                    self.assertEqual(canonical(old),frozen)
                    control,rr = ref(control,*request(control,mm))
                    self.assertEqual(canonical(r),canonical(rr))
                    m,_,_ = checked(a,new)
                    other,_ = ref.validate(control)
                    projected = projection(other.core,control['system']['core'])
                    expected = dict(control,system=dict(control['system'],core=projected))
                    self.assertEqual(canonical(a.unpack(new)),canonical(expected))
                    if mm is None:
                        audit(m,old['system']['core'],new['system']['core'],r['core'])
                    else:
                        counts.append(verify_remap(a,old,new,r))
                    h = db.commit(h,kind,q)
                    old = new
                self.assertEqual(h[:3],(5,2,3*10**6))
                self.assertEqual(counts,[3*f*f,peak,3*f*f])
            finally:
                db.close()
            digest = sha(p)
            rebuilt = CompactLevel(Compact(ROOT,f),F(200))
            db = Ledger(p,rebuilt.initial,rebuilt)
            try:
                self.assertEqual(canonical(db.verify(h)['state']),canonical(old))
            finally:
                db.close()
            self.assertEqual(sha(p),digest)
        print(json.dumps(dict(factor=f,level_mm=high,sea_cells=counts,events=h[0],
                              full_replay=True,unmerged_exact=True)),flush=True)

    def test_all(self):
        for f in (1,2,4):
            with self.subTest(f=f):
                self.cycle(f,5000,25*f*f)

    def test_partial(self):
        self.cycle(1,2500,10)

    def test_denied(self):
        a = CompactLevel(coarse,F(0))
        with TemporaryDirectory() as d:
            p = Path(d)/'deny.sqlite'
            db = Ledger(p,a.initial,a)
            try:
                h = token(db.genesis())
                original = sha(p)
                with self.assertRaisesRegex(ValueError,'insufficient opening'):
                    db.commit(h,*request(a.initial,5000))
                self.assertEqual(db.verify(h),db.genesis())
                self.assertEqual(sha(p),original)
                with self.assertRaisesRegex(ValueError,'level identity'):
                    a.validate(a.engine.initial)
            finally:
                db.close()


if __name__=='__main__':
    unittest.main(verbosity=2)
