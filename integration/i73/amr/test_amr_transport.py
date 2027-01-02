# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Controls for coupled remap, reflux and recovery on a disposable strip."""
from contextlib import closing
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from amr_transport import Trial, prepare, layout, check_pairs, remesh
from run_amr_transport import sequence, first_release, continue_batch


class Coupled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def setUp(self):
        from src.r02_epoch_ledger import Ledger
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'test.sqlite'
        self.model = Trial(1, 1, True)
        self.db = Ledger(self.path, self.model.initial, self.model)
        self.addCleanup(self.db.close)

    def step(self, state):
        kind, req, _ = self.model.decide(state)
        return self.model(state, kind, req)[0]

    def test_saved_matrix_counts_from_remaps(self):
        results = Path(__file__).resolve().parents[1]/'amr_transport_results.json'
        cases = json.loads(results.read_bytes())
        roster = {(r['n'],r['direction'],r['track']) for r in cases}
        self.assertEqual(roster, {(n,d,t) for n in (1,2,4) for d in (-1,1) for t in (False,True)})
        self.assertEqual(len(cases),len(roster))
        added = 0
        for r in cases:
            seen = set()
            states = r['topology']
            for left,right in zip(states,states[1:]):
                if right['action'] == 'follow':
                    new = set(right['columns'])-set(left['columns'])
                    self.assertFalse(new & seen)
                    self.assertTrue(new and r['track'])
                    seen.update(new)
            n = r['n']
            for c in seen:
                distance = (c-2*n if r['direction']>0 else 2*n-c-1)/n
                self.assertGreater(distance,2*9.81**.5*r['head'][2]/1e9)
            self.assertEqual(sorted(seen),r['follow_wholly_beyond_front'])
            added += len(seen)
        self.assertEqual(added,19)
        self.assertEqual(sum(r['windows'] for r in cases),224)
        self.assertEqual(sum(r['head'][0]+1 for r in cases),279)
        self.assertEqual(sum(r['corrections'] for r in cases),2900)

    def test_mask_and_clock(self):
        for cols in [(2,2), (3,2), (True,), (4,)]:
            with self.assertRaises(ValueError):
                layout(1, cols)
        origin = self.model.initial
        for bad in [dict(origin, epoch=1), dict(origin, pending=True),
                    dict(origin, tick=1), dict(origin, trial=Trial(1,-1,True).key)]:
            with self.assertRaises(ValueError):
                self.model.decide(bad)
        fine = self.step(origin)
        changed = deepcopy(fine)
        changed['core']['layers'][0][0].append(7)
        with self.assertRaises(ValueError):
            self.model.decide(changed)
        self.assertEqual(self.step(origin), fine)

    def test_inverse_and_reject(self):
        a = self.model.initial
        b = self.step(a)
        g = layout(1, (2,3))
        self.assertEqual(remesh(g, layout(1, ()), b['core'])[0], a['core'])
        c = self.step(b)
        prior = deepcopy(c)
        with self.assertRaisesRegex(ValueError, 'lossy coarsening'):
            remesh(g, layout(1, ()), c['core'])
        self.assertEqual(c, prior)
        d = self.step(c)
        self.assertEqual((d['epoch'], d['columns'], d['tick']), (2,[2],4_000_000))
        self.assertEqual(self.step(self.step(d))['columns'], [2,3])

    def test_refuse_remote_if_nonuniform(self):
        c = self.step(self.step(self.model.initial))
        grid = layout(1, tuple(c['columns']))
        from src.r02_joint_checkpoint import wire
        values = c['core']['stocks']
        wet = grid.index['r0c3/t0']
        values[wet] = wire((F(1,8),F(),F(),F(1,8)))
        self.assertEqual(self.model.decide(c)[2], 'retain_nonuniform')
        self.assertEqual(self.step(c)['columns'], [2,3])

    def test_register_coverage_and_payment(self):
        from window import HydroWindow
        grid = layout(1, (2,3))
        x, _ = grid.model.validate(self.step(self.model.initial)['core'])
        dt = F(1,500)
        solve = HydroWindow(grid, dt)
        logs = []
        for _ in range(2):
            x, log = solve(grid.mesh, x, dt, 1, (F(),)*len(x), ratio=1)
            logs.append(log[0][2])
        reg = solve.correction
        self.assertEqual(len(check_pairs(grid,logs,reg)),len(reg))
        bad = dict(reg)
        k, v = bad.popitem()
        for faces, corr in [(logs[:1],reg), (logs,bad), (logs, {**reg,k:(v[0]+1,*v[1:])}),
                            ([logs[0],logs[1]+logs[1]],reg), (logs[::-1],reg)]:
            with self.assertRaises(ValueError):
                check_pairs(grid,faces,corr)

    def test_wrong_epoch_and_double_apply(self):
        from src.r02_epoch_ledger import token
        initial = token(self.db.genesis())
        kind, q, _ = self.model.decide(self.model.initial)
        head = self.db.commit(initial, kind, q)
        for key in [(head[0],0,*head[2:]),initial,head]:
            with self.assertRaises(ValueError):
                self.db.commit(key, kind, q)
        self.db.verify(head)

    def test_rehashed_receipt(self):
        from src.r02_epoch_ledger import pin, canonical
        head = first_release(self.db,self.model)
        e = self.db.verify(head)
        e['receipt']['quadrants_verified'] = 0
        self.db.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',
                           (pin(e), canonical(e), head[0]))
        with self.assertRaisesRegex(ValueError, 'replay mismatch'):
            self.db.verify(head)

    def test_batch_rollback(self):
        from src.r02_epoch_ledger import token
        e = self.db.genesis()
        chain = [token(e), *(k for k, _ in sequence(self.db,e))]
        head = first_release(self.db,self.model)
        with self.assertRaisesRegex(ValueError,'restart divergence'):
            continue_batch(self.db,head,[*chain[:-1],head])
        self.db.verify(head)
        self.assertEqual(continue_batch(self.db,head,chain),chain[-1])
        with self.assertRaisesRegex(ValueError,'resume prefix'):
            continue_batch(self.db,chain[-1],chain)
        self.db.verify(chain[-1])

    def test_crash_either_side_of_merge(self):
        from src.r02_epoch_ledger import token, Ledger
        e = self.db.genesis()
        for _ in range(2):
            k,q,_ = self.model.decide(e['state'])
            e = self.db.verify(self.db.commit(token(e),k,q))
        k,q,_ = self.model.decide(e['state'])
        merged = self.db.next(e,k,q)
        script = """
import sys
from amr_transport import prepare, Trial
prepare()
from src.r02_epoch_ledger import Ledger, token
m=Trial(1,1,True)
db=Ledger(sys.argv[1],m.initial,m)
e=db._replay()
k,q,tag=m.decide(e['state'])
if tag!='release': raise ValueError('expected merge')
db.commit(token(e),k,q,crash=sys.argv[2])
"""
        for side, code, event in [('before',81,e),('after',82,merged)]:
            result = subprocess.run([sys.executable,'-c',script,str(self.path),side],
                                    cwd=Path(__file__).resolve().parent,timeout=30)
            self.assertEqual(result.returncode,code)
            with closing(Ledger(self.path,self.model.initial,self.model)) as db:
                self.assertEqual(db.verify(token(event)),event)


if __name__ == '__main__':
    unittest.main()
