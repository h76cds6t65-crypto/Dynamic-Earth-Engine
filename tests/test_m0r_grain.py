import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import civ_grain as g, m0_v19 as r, road_logistics as trade, core_recovery_audit as audit
from src.m0 import MAX, Rejected
from tools.experiment_m0r04 import sequence, exercise, C

class GrainTests(unittest.TestCase):
    def test_debit_credit(self):
        v=r.genesis()['civil']['villages'];before=copy.deepcopy(v)
        self.assertEqual(g.adjust(v,'A',2,incoming=False),2);self.assertEqual(v['A']['grain_g'],10)
        g.adjust(v,'A',2,incoming=True);self.assertEqual(v,before)
    def test_invalid_without_mutation(self):
        for key,q,direction in [('X',1,False),('A',0,False),('A',True,True),('A',-1,True),('A',13,False),('A',MAX,True),('A',1,1)]:
            v=r.genesis()['civil']['villages'];before=copy.deepcopy(v)
            with self.subTest(key=key,q=q,direction=direction),self.assertRaises(Rejected):g.adjust(v,key,q,incoming=direction)
            self.assertEqual(v,before)
    def test_routes(self):
        # M0R-16 replays the owner on isolated reference state before actual execution.
        # Distinguish those calls, not simply relax the old total-call assertion.
        from src import due_envelope as due
        original=g.adjust; reference=due.reference
        for kind in ('baseline','delegated','hold'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as root:
                calls=[]; in_reference=False
                def ref(*args,**kwargs):
                    nonlocal in_reference
                    in_reference=True
                    try:return reference(*args,**kwargs)
                    finally:in_reference=False
                def adjust(rows,village,amount,*,incoming):
                    before=rows[village]['grain_g']; result=original(rows,village,amount,incoming=incoming)
                    calls.append((in_reference,incoming,rows,village,amount,before,rows[village]['grain_g']))
                    return result
                w=r.World(Path(root)/'world.db')
                try:
                    with patch.object(due,'reference',side_effect=ref),patch.object(g,'adjust',side_effect=adjust):
                        for actor,p,lease in sequence(kind):w.execute(actor,p,lease)
                    actual=[x for x in calls if not x[0]]; refs=[x for x in calls if x[0]]
                    self.assertEqual([x[1] for x in actual],[False,True])
                    self.assertEqual([x[1] for x in refs],[False] if kind=='delegated' else [])
                    if refs:
                        self.assertIsNot(refs[0][2],actual[0][2]);self.assertEqual(refs[0][3:],actual[0][3:])
                    for _,incoming,_,_,amount,before,after in calls:
                        self.assertEqual(after-before,amount if incoming else -amount)
                    final=w.verify();self.assertEqual(final['trade']['tokens'],{'A':23,'B':17} if kind=='baseline' else {'A':22,'B':18})
                    # Verify the physical grain ledger and empty in-transit stock.
                    self.assertEqual(trade.cargo(final['trade']),0);trade.verify(final)
                finally:w.close()
    def test_hold_does_not_credit(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'world.db')
            try:
                for actor,p,lease in sequence('hold')[:6]:w.execute(actor,p,lease)
                self.assertEqual(w.snapshot()['trade']['contracts']['x']['status'],'HELD');self.assertEqual(trade.cargo(w.snapshot()['trade']),1)
                self.assertEqual(w.snapshot()['trade']['tokens'],{'A':20,'B':20})
            finally:w.close()
    def test_dispatch_rollback_after_owner_write(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'world.db')
            try:
                cmds=sequence('hold');
                for actor,p,lease in cmds[:2]:w.execute(actor,p,lease)
                prior=audit.snapshot(w);orig=g.adjust
                def fault(*args,**kwargs):
                    orig(*args,**kwargs);raise Rejected('after staged write')
                with patch.object(g,'adjust',side_effect=fault),self.assertRaises(Rejected):w.execute(*cmds[2])
                self.assertEqual(audit.snapshot(w),prior);w.execute(*cmds[2]);self.assertEqual(w.verify()['trade']['contracts']['x']['status'],'IN_TRANSIT')
            finally:w.close()
    def test_delivery_rollback_after_owner_write(self):
        with tempfile.TemporaryDirectory() as root:
            w=r.World(Path(root)/'world.db');cmds=sequence('hold');orig=g.adjust
            try:
                for cmd in cmds[:-1]:w.execute(*cmd)
                prior=audit.snapshot(w)
                def fault(*args,**kwargs):
                    orig(*args,**kwargs);raise Rejected('after staged write')
                with patch.object(g,'adjust',side_effect=fault),self.assertRaises(Rejected):w.execute(*cmds[-1])
                self.assertEqual(audit.snapshot(w),prior);w.execute(*cmds[-1]);self.assertEqual(w.verify()['trade']['contracts']['x']['status'],'DELIVERED')
            finally:w.close()
    def test_legacy_entry_default(self):
        from src import m0_v18 as old
        s=old.genesis()
        with patch.object(g,'adjust',side_effect=AssertionError('legacy called owner')):
            for a,p,_ in sequence('hold')[:3]:s,_=old.apply(a,dict(p,**old.identity('civil')),s)
        self.assertEqual(s['trade']['contracts']['x']['status'],'IN_TRANSIT')
    def test_persistent_replay(self):
        with tempfile.TemporaryDirectory() as root:
            for kind in ('baseline','delegated','hold'):self.assertTrue(exercise(root,kind)['events'])
if __name__=='__main__':unittest.main()
