import copy
import unittest
from src.m0 import Rejected
from tools.experiment_m0r192_basis import specific, BASIS, PASSIVE, science, fixtures, native


class Basis(unittest.TestCase):
    def test_reference(self):
        result = science()
        self.assertEqual(result['native_steps'], 884)
        self.assertGreater(result['unequal_salt_stationary_steps'], 0)
        self.assertGreater(result['negative_factors'], 0)
        self.assertEqual(result['outputs'][1]['factor'], '0')
        self.assertEqual(result['outputs'][2]['factor'], '-1')

    def test_units_and_passive(self):
        rows = next(fixtures())[0]
        rows['upper'].update(salt_ng=35, water_ng=965, nitrate_pmol=500, alkalinity_peq=120)
        orig = copy.deepcopy(rows)
        q = specific(rows, BASIS, PASSIVE, reduced=True)['layers']
        self.assertIsNone(q['river'])
        self.assertEqual(q['upper']['kg_bulk_salt_per_kg'], (7,200))
        self.assertEqual(q['upper']['mol_NO3_per_kg'], (1,2))
        self.assertEqual(q['upper']['eq_alkalinity_per_kg'], (3,25))
        self.assertEqual(q['upper']['J_ideal_per_kg'], (2000,1))
        self.assertEqual(rows, orig)

    def test_basis_rejection(self):
        rows = next(fixtures())[0]
        for k in BASIS:
            with self.subTest(k=k), self.assertRaises(Rejected):
                specific(rows, dict(BASIS, **{k:'wrong'}), PASSIVE)
        with self.assertRaises(Rejected):
            specific(rows, BASIS, 'add_traces_to_salt')

    def test_inventory_rejection(self):
        for field, value in (('heat_nj',1),('salt_ng',1),('o2_pmol',1),('water_ng',False)):
            rows = next(fixtures())[0]
            rows['river'][field] = value
            with self.assertRaises(Rejected):
                specific(rows, BASIS, PASSIVE)
        rows['upper'] = dict.fromkeys(BASIS, 0)
        rows['river']['water_ng'] = 0
        with self.assertRaises(Rejected):
            specific(rows, BASIS, PASSIVE)

    def test_pulse_is_finite(self):
        rows, air, *_ = next(fixtures())
        with self.assertRaises(Rejected):
            native(rows, air, 0, 1, 0, 0)
        with self.assertRaises(Rejected):
            native(rows, air, 0, 0, 0, air+1)
