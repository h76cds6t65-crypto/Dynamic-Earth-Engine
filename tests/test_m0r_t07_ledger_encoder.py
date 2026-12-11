import unittest
from dataclasses import make_dataclass
from fractions import Fraction
import gzip

from src.mixed_bed_candidate import Column, Receipt
from src.mixed_ledger_candidate import line
from src.mixed_ledger_encoder_candidate import canonical_line
from src.mixed_shear_candidate import Material, Stress
from tools.benchmark_m0r102_ledger import BASELINE, CANDIDATE, run


class LedgerEncoderTests(unittest.TestCase):
    def test_nested_records(self):
        col = Column(1, 1, 2, 3, -1, 1600, 0)
        receipt = Receipt(col, col, Fraction(0), Fraction(0), Fraction(-1), Fraction(-1))
        value = {"沉積": [receipt, col], "stress": Stress("SUPPORTED", None, Fraction(0))}
        self.assertEqual(line(value), canonical_line(value))
        self.assertEqual(value["沉積"][0].before, col)

    def test_fraction_and_wire_format(self):
        q = Fraction(-((1 << 2000) + 3), (1 << 17000) + 1)
        value = {"z": ["雨\n水", None, -0.0], "a": [q, -q, Fraction(0)]}
        self.assertEqual(line(value), canonical_line(value))
        self.assertTrue(canonical_line(value).endswith(b"\n"))

    def test_fallback(self):
        wrapper = make_dataclass("Wrapper", [("item", object), ("hidden", int)])
        self.assertEqual(canonical_line(wrapper(Material(), 4)), line(wrapper(Material(), 4)))

    def test_invalid_values(self):
        for value, error in ((object(), TypeError), (float("nan"), ValueError),
                             ({"v": float("inf")}, ValueError)):
            for encoder in (line, canonical_line):
                with self.assertRaises(error):
                    encoder(value)

    def test_fixed_grid_control(self):
        _, science, data = run(4, BASELINE)
        _, candidate, compressed = run(4, CANDIDATE)
        self.assertEqual(science, candidate)
        self.assertEqual(data, compressed)
        self.assertEqual(gzip.decompress(data), gzip.decompress(compressed))
