import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from contextlib import closing

from src import physical_durable_candidate as db
from src.m0 import Rejected
from tools.experiment_m0r209_profile import one
from tools.experiment_m0r209_transaction import PinWorld, World, case, joined, make_plan, stale


class Transaction(TestCase):
    def test_replay_counts_and_output(self):
        p = one(4)
        self.assertEqual(p['calls']['checkpoint.transition'],12)
        self.assertEqual(p['calls']['sqlite.commit'],24)
        self.assertEqual(joined(4,'baseline'), joined(4,'pins'))

    def test_stale(self):
        with TemporaryDirectory() as root:
            self.assertEqual(stale(Path(root)), 'stale state')

    def test_post_native_mutation(self):
        original = db.water_step
        def mutate(c,s,f):
            r = original(c,s,f)
            s['state']['land']['version'] += 1
            return r
        c,s,df = case(2)
        for cls in (World, PinWorld):
            with TemporaryDirectory() as root, closing(cls(Path(root)/'a',c,s)) as w:
                cmd = make_plan(2,w,s,df)[0][0]
                with patch.object(db,'water_step',mutate):
                    with self.assertRaisesRegex(Rejected,'native pins/residual'):
                        w.execute(cmd)
                self.assertEqual(w.verify(),s)

    def test_native_stage_corruption(self):
        original = db.water_step
        def corrupt(c,s,f):
            r = original(c,s,f)
            r['stages'] = r['stages'][:-1]
            return r
        c,s,df = case(0)
        with TemporaryDirectory() as root, closing(PinWorld(Path(root)/'a',c,s)) as w:
            cmd = make_plan(0,w,s,df)[0][0]
            with patch.object(db,'water_step',corrupt):
                with self.assertRaisesRegex(Rejected,'stage bounds'):
                    w.execute(cmd)
            self.assertEqual(w.verify(),s)
            self.assertEqual(json.loads(w.execute(cmd))['seq'],1)
