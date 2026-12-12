import tempfile
import unittest
from unittest.mock import patch

from src.m0 import Rejected, digest
from src.physical_durable_candidate import World
from src.streaming_capture_candidate import capture_streaming
from tools.experiment_m0r166_physical_durable import case
from tools.experiment_m0r201_profile import Meter
from tools.experiment_m0r201_replay import ARM, build, faults, run, trace


class Replay(unittest.TestCase):
    def test_empty_and_mode(self):
        with tempfile.TemporaryDirectory() as root:
            c, s, _ = case(0)
            p = root+'/empty'
            World(p, c, s).close()
            args = (p, c, s, digest(s))
            self.assertEqual(ARM['original'](*args), ARM['wire'](*args))
            with self.assertRaises(Rejected):
                capture_streaming(*args, canonical_wire=1)

    def test_repeated_prefix(self):
        with tempfile.TemporaryDirectory() as root:
            a = build(root, 2, 8)
            args = (*a[:3], digest(a[3]))
            for _ in range(2):
                cap, calls, error = trace(ARM['wire'], *args)
                self.assertEqual(calls, list(range(1,10)))
                self.assertIsNone(error)
                self.assertEqual(cap, run(a, ARM['original']))

    def test_error_position_and_precedence(self):
        with tempfile.TemporaryDirectory() as root:
            a = build(root, 1, 4)
            self.assertEqual(len(faults(root, a)), 17)
            with patch('src.streaming_capture_candidate._canonical_pin') as hash_wire:
                with self.assertRaisesRegex(Rejected, 'stale head'):
                    ARM['wire'](*a[:3], 'bad')
                hash_wire.assert_not_called()

    def test_attribution(self):
        with tempfile.TemporaryDirectory() as root:
            a = build(root, 3, 2)
            ref = run(a, ARM['original'])
            for fn in ARM.values():
                cap, row = Meter().profile(lambda:run(a, fn))
                self.assertEqual(cap, ref)
                self.assertEqual(row['calls']['advance'], 3)
                self.assertEqual(sum(row['exclusive_ns'].values()), row['inclusive_ns']['other'])
