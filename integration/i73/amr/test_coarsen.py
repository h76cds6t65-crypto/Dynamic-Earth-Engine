# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
import os
import unittest
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from coastal_amr import CoastalAMR
from coarsen import commit,request
from cycle import PLAN,NS
from worker import Bridge

ROOT = Path(os.environ['M1_ROOT']).resolve()
model = CoastalAMR(ROOT,1)
from src.r02_epoch_ledger import Ledger,pin,token
from transfer import SUB


class Partial(unittest.TestCase):
    def test_live_restrict_and_refine_again(self):
        with TemporaryDirectory() as tmp, Bridge(ROOT).installed():
            db = Path(tmp)/'cycle.sqlite'
            with closing(Ledger(db,model.initial,model)) as ledger:
                h = token(ledger.genesis())
                def step(kind,**args):
                    opening = pin(ledger.verify(h)['state'])
                    return ledger.commit(h,kind,dict(opening=opening,**args))
                h = step('remap',mask=PLAN[0])
                h = step('advance',dt_ns=NS)
                past = h
                h,report = commit(ledger,h,PLAN[0])
                self.assertEqual(report,dict(accepted=[[0,0],[0,1]],retained=[[[1,1],'physical']]))
                self.assertEqual(ledger.verify(h)['state']['mask'],[[1,1]])
                self.assertEqual(commit(ledger,h,[[1,1]])[0],h)
                with self.assertRaises(ValueError):
                    commit(ledger,past,PLAN[0])
                h = step('advance',dt_ns=NS)
                h = step('remap',mask=PLAN[0])
                h = step('advance',dt_ns=NS)
            with closing(Ledger(db,model.initial,model)) as ledger:
                self.assertEqual(token(ledger.verify(h)),h)
                self.assertEqual(h[:3],(6,3,3*NS))

    def test_remainder_blocks_only_affected_supports(self):
        mask = [[0,0],[2,2],[2,3]]
        state,_ = model(model.initial,'remap',dict(opening=pin(model.initial),mask=mask))
        grid = model.grid(frozenset(map(tuple,mask)))
        with self.assertRaisesRegex(ValueError,'active parents'):
            request(model,state,[[4,4]])
        radial = next(v for k,v in grid.debtmap.items() if len(k)==5 and k[1]==12)
        local = grid.debtmap['E',12]
        shared = grid.debtmap['T',12,13]
        for parts,why in ((radial,'internal remainder'),(local,'local remainder'),(shared,'shared remainder')):
            s = deepcopy(state)
            s['physical']['debts'] = {parts[-1][2]:1}
            original = pin(s)
            q,r = request(model,s,mask)
            self.assertIn([[2,2],why],r['retained'])
            self.assertIn([0,0],r['accepted'])
            self.assertEqual(len(r['retained']),2 if parts is shared else 1)
            closed,_ = model(s,'remap',q)
            self.assertEqual(sum(closed['physical']['debts'].values()),1)
            self.assertEqual(original,pin(s))
        s = deepcopy(state)
        s['physical']['debts'] = {k:SUB-1 for _,_,k in local}
        q,r = request(model,s,mask)
        self.assertEqual(q['mask'],[[2,2]])
        model(s,'remap',q)
        s = deepcopy(state)
        s['physical']['debts'] = {shared[-1][2]:1}
        q,r = request(model,s,[[2,2]])
        self.assertEqual(q['mask'],[[0,0],[2,3]])
        model(s,'remap',q)


if __name__=='__main__':
    unittest.main(verbosity=2)
