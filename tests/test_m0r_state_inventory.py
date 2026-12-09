import copy
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as runtime, m0_v18 as base
from src import state_inventory as inv
from src.m0 import canonical
from tools.experiment_m0r17 import sequence
from tools.experiment_m0r18 import cohort
from src.delegation import CYCLE


def node_count(x):
    if type(x) is dict:
        return 1 + sum(node_count(v) for v in x.values())
    if type(x) is list:
        return 1 + sum(node_count(v) for v in x)
    return 1


def abstract(root, observe):
    path = Path(root) / 'abstract.db'
    w = runtime.World(path)
    def run(actor, op, **args):
        s = w.snapshot()
        p = runtime.command(str(s['version']), s['version'], op, **args)
        receipt = w.execute(actor, p, s['generation'])
        assert w.execute(actor, p, w.snapshot()['generation']) == receipt
        observe(w.snapshot())
    try:
        run('alice', 'schedule', event_id='x/y', due=CYCLE, priority=2,
            move=base.movement(amount=2), reserve=True)
        run('coordinator', 'step', to=CYCLE)
        run('admin', 'permission', subject='bob', kind='water', allow=False)
        w.checkpoint()
        before = canonical(w.verify())
    finally:
        w.close()
    w = runtime.World(path)
    try:
        assert canonical(w.verify()) == before
        observe(w.snapshot())
    finally:
        w.close()


def collect():
    """Exercise actual committed snapshots, including all delegated operation variants."""
    root = inv.compile_registry()
    seen = {}
    snapshots = 0
    def observe(s):
        nonlocal snapshots
        before = canonical(s)
        counts = inv.audit_snapshot(s, root)
        if sum(counts.values()) != node_count(s) or canonical(s) != before:
            raise AssertionError('node coverage or read-only violation')
        for key, count in counts.items():
            seen[key] = seen.get(key, 0) + count
        snapshots += 1
    original = runtime.World.snapshot
    def snapshot(w):
        s = original(w)
        observe(s)
        return s
    with tempfile.TemporaryDirectory() as directory, patch.object(runtime.World, 'snapshot', snapshot):
        for profile in ('civil', 'natural'):
            observe(runtime.genesis(profile))
        for name in ('direct', 'flood', 'trade', 'budget', 'natural', 'conflict', 'rotate'):
            sequence(directory, name)
        cohort(directory)
        abstract(directory, observe)
    return snapshots, seen


class StateInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = inv.compile_registry()

    def check(self, state):
        return inv.audit_snapshot(state, self.registry)

    def test_profiles_and_exact_node_count(self):
        for profile in ('civil', 'natural'):
            s = runtime.genesis(profile)
            before = canonical(s)
            counts = self.check(s)
            self.assertEqual(sum(counts.values()), node_count(s))
            self.assertEqual(canonical(s), before)
            self.assertEqual(counts, inv.audit_snapshot(s))

    def test_all_registered_patterns_observed(self):
        snapshots, seen = collect()
        with inv.REGISTRY.open(newline='', encoding='utf-8') as file:
            expected = {tuple(row['path'].split('/')) if row['path'] else ()
                        for row in csv.DictReader(file)}
        self.assertGreater(snapshots, 20)
        self.assertEqual(set(seen), expected)

    def test_unknown_missing_and_wrong_types(self):
        for path, operation in [
            ((), lambda x: x.update(extra=1)),
            (('natural','config'), lambda x: x.pop('factor')),
            (('natural','config','registry','water_ng/r0c0'), lambda x: x.update(mutable=1)),
            (('civil','villages','A','health'), lambda x: x.update(named_level=True)),
            (('civil','villages','A','dependents'), lambda x: x.append(0)),
            (('civil','villages','A','dependents'), lambda x: x.pop()),
            (('land','parcels','r2c2'), lambda x: x.append('unexpected')),
            (('stock','water'), lambda x: x.update(C=0)),
            (('permissions',), lambda x: x.pop('alice')),
            (('trade','tokens'), lambda x: x.update(A=False)),
        ]:
            s = runtime.genesis()
            target = s
            for key in path:
                target = target[key]
            operation(target)
            before = canonical(s)
            with self.subTest(path=path), self.assertRaises(inv.InventoryError):
                self.check(s)
            self.assertEqual(canonical(s), before)

    def test_dynamic_map_keys_are_structural(self):
        s = runtime.genesis()
        p = runtime.command('a', 0, 'schedule', event_id='a/b', due=CYCLE,
                            priority=0, move=base.movement(), reserve=True)
        s, _ = runtime.apply('alice', p, s)
        self.assertTrue(any('/' in k for k in s['pending']))
        self.check(s)
        key = next(iter(s['pending']))
        s['pending'][key]['move']['amount'] = True
        with self.assertRaises(inv.InventoryError):
            self.check(s)

    def test_delegation_args_discriminator(self):
        from src.delegation import zero
        s = runtime.genesis()
        p = runtime.command('plan', 0, 'delegate', plan_id='p', principal='alice',
                            expires=2*CYCLE, budget=dict(zero(), material_g=2, work_slots=2),
                            actions=[dict(due=CYCLE, op='build', args=dict(project_id='a', plot='r3c2', kind='farm'))])
        s, _ = runtime.apply('admin', p, s)
        self.check(s)
        for change in ('missing', 'foreign', 'op'):
            q = copy.deepcopy(s)
            a = q['delegations']['p']['actions'][0]
            if change == 'missing': a['args'].pop('kind')
            if change == 'foreign': a['args']['price'] = 1
            if change == 'op': a['op'] = 'accept'
            with self.subTest(change=change), self.assertRaises(inv.InventoryError):
                self.check(q)

    def test_profile_isolation(self):
        for profile, key, value in [('natural','civil',runtime.genesis()['civil']),
                                    ('civil','trade',None), ('natural','permissions',{'alice': []}),
                                    ('civil','profile','other')]:
            s = runtime.genesis(profile)
            s[key] = value
            with self.subTest(profile=profile,key=key), self.assertRaises(inv.InventoryError):
                self.check(s)

    def test_registry_duplicate_or_missing_parent(self):
        original = inv.REGISTRY.read_text(encoding='utf-8')
        lines = original.splitlines()
        for bad in (original + lines[1] + '\n', '\n'.join(x for x in lines if not x.startswith('natural/config,')) + '\n'):
            with tempfile.TemporaryDirectory() as d:
                path = Path(d)/'bad.csv'; path.write_text(bad, encoding='utf-8')
                with self.assertRaises(inv.InventoryError): inv.compile_registry(path)

if __name__ == '__main__':
    unittest.main()
