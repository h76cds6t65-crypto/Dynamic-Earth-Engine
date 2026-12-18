"""Original I65 evolution, finite reservoir, two zero-time sea-level events."""
from copy import deepcopy
from fractions import Fraction as F
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from resume import model_args, model_for, sha, environment
from run_common import load_audit

ROOT = Path(os.environ['M1_ROOT']).resolve()
environment()
m1 = model_for(model_args(ROOT, 1))
sys.path.insert(0, str(ROOT/'I71'))
from forced_level import ForcedLevel, wire, pin, exact, kinetic, support
from src.r02_epoch_ledger import Ledger, token, canonical
from layered import mass
audit, _ = load_audit(ROOT/'I62/overlay/test_bounded.py')


def request(s, mm):
    if mm is None:
        return 'advance', dict(opening=pin(s), dt_ns=10**6)
    return 'remap', dict(opening=pin(s), level_mm=mm)


def checked(a, s):
    adapter, (w, solid, carbon) = a.validate(s)
    state = s['system']['core']
    m = adapter.core
    x, ls = m.validate(state)
    assert sum(v[0]+l[2] for v,l in zip(x,ls)) + w == m.water0+a.base.water0+exact(state['rain'])
    assert sum(v[3]+mass(l[0]+l[1]) for v,l in zip(x,ls)) + solid == m.solid0+a.base.solid0
    assert sum(map(sum,state['carbon'].values())) + carbon == m.carbon0+a.base.carbon0
    return m, x, ls


def verify_remap(a, old, s, rec):
    before, x, ls = checked(a, old)
    after, y, beds = checked(a, s)
    assert old['tick'] == s['tick']
    src, dst = old['system']['core'], s['system']['core']
    assert src['rain'] == dst['rain']
    assert set(rec['feedback_cancelled']).isdisjoint(dst['debts'])
    assert rec['feedback_cancelled'] | dst['debts'] == src['debts']
    assert all(k not in after.allowed_debts for k in rec['feedback_cancelled'])
    for i,k in enumerate(after.keys):
        assert ls[i][:2] == beds[i][:2]
        if not after.sea[i]:
            assert x[i] == y[i] and ls[i] == beds[i] and src['carbon'][k] == dst['carbon'][k]
    for j in (1,2):
        assert sum(v[j]-r[j] for v,r in zip(y,x)) == exact(rec['impulse'][j-1])
    assert sum(kinetic(r[0],r[1:3])-kinetic(v[0],v[1:3]) for r,v in zip(x,y)) == exact(rec['kinetic_loss_J'])
    assert sum(before.sea)+len(rec['inundated'])-len(rec['disconnected']) == sum(after.sea)
    return sum(after.sea)


class TestCoast(TestCase):
    def test_forced(self):
        for f in (1,2,4):
            m = m1 if f == 1 else model_for(model_args(ROOT, f))
            original = (m.level,m.sea,m.initial['context'],set(m.allowed_debts))
            a = ForcedLevel(m,F(200))
            with TemporaryDirectory() as d:
                p = Path(d)/'cycle.sqlite'
                l = Ledger(p,a.initial,a)
                h = token(l.genesis())
                s = a.initial
                counts = [sum(m.sea)]
                try:
                    for mm in (None,5000,None,0,None):
                        old = s
                        kind,q = request(s,mm)
                        opening = canonical(old)
                        s,receipt = a(s,kind,q)
                        assert canonical(old) == opening
                        if mm is None:
                            core,_,_ = checked(a,s)
                            audit(core,old['system']['core'],s['system']['core'],receipt['core'])
                        else:
                            counts.append(verify_remap(a,old,s,receipt))
                        h = l.commit(h,kind,q)
                    assert h[:3] == (5,2,3000000) and counts == [3*f*f,25*f*f,3*f*f]
                finally:
                    l.close()
                digest = sha(p)
                reopened = Ledger(p,a.initial,a)
                try:
                    assert reopened.verify(h)['state'] == s and sha(p) == digest
                finally:
                    reopened.close()
                assert original == (m.level,m.sea,m.initial['context'],m.allowed_debts)
                print(json.dumps(dict(factor=f,sea_cells=counts,head=h,full_replay=True)),flush=True)

    def test_partial(self):
        a = ForcedLevel(m1,F(200))
        s = a.initial
        counts = [sum(m1.sea)]
        for i, mm in enumerate([None]*40+[2500,None,0,None],1):
            old = s
            s,r = a(old,*request(old,mm))
            m,_,_ = checked(a,s)
            if mm is None:
                audit(m,old['system']['core'],s['system']['core'],r['core'])
            else:
                counts.append(verify_remap(a,old,s,r))
                if mm:
                    sed = exact(r['solid_to_ocean_kg'])*10**12
                    tag = r['carbon_to_ocean_ng']
                    cancelled = len(r['feedback_cancelled'])
                    assert sed > 0 and tag > 0 and cancelled and exact(r['kinetic_loss_J']) > 0
        assert counts == [3,10,3] and s['tick'] == 42000000
        print(json.dumps(dict(factor=1,sea_cells=counts,events=i,solid_ng=str(sed),carbon_ng=tag,
                              cancelled=cancelled,state_pin=pin(s))),flush=True)

    def test_denied(self):
        a = ForcedLevel(m1,F(0))
        with TemporaryDirectory() as d:
            p = Path(d)/'deny.sqlite'
            l = Ledger(p,a.initial,a)
            h = token(l.genesis())
            digest = sha(p)
            try:
                for mm, msg in ((5000,'insufficient opening'),(5001,'range'),(-2001,'range'),
                                (True,'range'),(2.5,'range'),(0,'unchanged')):
                    with self.assertRaisesRegex(ValueError,msg):
                        l.commit(h,*request(a.initial,mm))
                    assert sha(p) == digest and l.verify(h) == l.genesis()
            finally:
                l.close()

    def test_budget(self):
        a = ForcedLevel(m1,F(200))
        s,receipt = a(a.initial,*request(a.initial,2500))
        required = exact(receipt['water_in_m3'])
        assert required > 0
        b = ForcedLevel(m1,required)
        close,_ = b(b.initial,*request(b.initial,2500))
        assert b.validate(close)[1][0] == exact(receipt['water_out_m3'])
        shortage = ForcedLevel(m1,required-F(1,10**15))
        with self.assertRaisesRegex(ValueError,'insufficient opening'):
            shortage(shortage.initial,*request(shortage.initial,2500))
        forged = deepcopy(s)
        forged['level_mm'] = 0
        with self.assertRaises(ValueError):
            a.validate(forged)
        forged = deepcopy(s)
        forged['system']['ocean']['water_m3'] = wire(F(0))
        with self.assertRaises(ValueError):
            a.validate(forged)
        with self.assertRaises(ValueError):
            a(s,*request(a.initial,5000))
        assert m1.allowed_debts == support(m1)


if __name__ == '__main__':
    main()
