import unittest
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from src.land_cover_candidate import Cell, World, totals
from src.ecological_recovery_candidate import initialize, dry_total
from src.lineage_authority_candidate import Authority

KEY = b'TEST ONLY NOT PRODUCTION SECRET!' + b'!'


def fixture():
    return World((Cell('p', 10000, 6000, 2500, 1500, 60000000),), work_left=5000)


class TestLineage(unittest.TestCase):
    def setUp(self):
        self.a = Authority('test-session', KEY, fixture())
        self.g = self.a.head()

    def test_authenticity_and_freshness(self):
        s, _ = self.a.apply(self.g, 'split', parent_id='p')
        self.assertTrue(self.a.authenticate(self.g))
        with self.assertRaises(ValueError): self.a.apply(self.g, 'split', parent_id='p')
        for forged in (replace(s, tag='0'*64), replace(s, records=()), replace(s, state=replace(s.state, work_left=9999)), replace(s, world_id='other')):
            self.assertFalse(self.a.authenticate(forged))
            with self.assertRaises(ValueError): self.a.apply(forged, 'merge', parent_id='p')
        self.assertEqual(self.a.head(), s)

    def test_wrong_key_and_session(self):
        self.assertFalse(Authority('test-session', b'x'*32, fixture()).authenticate(self.g))
        self.assertFalse(Authority('different', KEY, fixture()).authenticate(self.g))
        with self.assertRaises(ValueError): Authority('x', b'x', fixture())

    def test_nested_and_roundtrip(self):
        s, _ = self.a.apply(self.g, 'split', parent_id='p')
        n, _ = self.a.apply(s, 'split', parent_id='p/0')
        with self.assertRaises(ValueError): self.a.apply(n, 'merge', parent_id='p')
        r, _ = self.a.apply(n, 'merge', parent_id='p/0')
        out, _ = self.a.apply(r, 'merge', parent_id='p')
        self.assertEqual(replace(out.state, version=0), self.g.state)
        self.assertEqual(out.records, ())
        self.assertEqual(out.state.version, 4)

    def test_edited_and_failed_atomic(self):
        s, _ = self.a.apply(self.g, 'split', parent_id='p')
        n, _ = self.a.apply(s, 'convert', cell_id='p/0', operation='clear', area_m2=1000)
        with self.assertRaises(ValueError): self.a.apply(n, 'merge', parent_id='p')
        self.assertEqual(self.a.head(), n)
        out, _ = self.a.apply(n, 'merge', parent_id='p', acknowledge_loss=True)
        self.assertEqual(totals(out.state)['dry_total_g'], 60000000)
        self.assertEqual(totals(out.state)['area_m2'], 10000)
        self.assertEqual(out.state.work_left, 3000)
        with self.assertRaises(ValueError): self.a.apply(out, 'merge', parent_id='p')

    def test_concurrent_same_head(self):
        def attempt(_):
            try: self.a.apply(self.g, 'split', parent_id='p'); return True
            except ValueError: return False
        with ThreadPoolExecutor(2) as pool: results = list(pool.map(attempt, range(2)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(self.a.head().state.version, 1)

    def test_recovery_separate(self):
        a = Authority('eco', KEY, initialize(fixture()))
        g = a.head()
        with self.assertRaises(ValueError): a.apply(g, 'split', parent_id='p')
        s, receipt = a.apply(g, 'advance', budgets_g={'p':750000}, seed_access=frozenset({'p'}))
        self.assertEqual(dry_total(s.state)-dry_total(g.state), 750000)
        self.assertEqual(receipt['dry_residual_g'], 0)
        self.assertFalse(a.authenticate(replace(s, state=replace(s.state, period=2))))
        self.assertTrue(a.authenticate(s))
        b = Authority('eco', KEY, initialize(fixture()))
        self.assertEqual(b.apply(b.head(), 'advance', budgets_g={'p':750000}, seed_access=frozenset({'p'}))[0], s)
