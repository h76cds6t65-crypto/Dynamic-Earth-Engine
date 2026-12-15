"""Keep the imported cross-topology integration in the normal test suite."""
import unittest
from tools.experiment_r01_topology_continuation import science


class M1IntegrationR01(unittest.TestCase):
    def test_exact_continuation(self):
        result = science()
        self.assertEqual(result['cases'], 6)
        self.assertEqual(result['continued_steps'], 48)
        self.assertEqual(result['remaps'], 6)
        self.assertEqual(result['exact_global_checks'], 24)
        self.assertEqual(result['mixed_windows'], 90)
        self.assertEqual(result['stale_rejections'], 18)
        self.assertEqual(result['segmented_exact_cases'], 6)
        self.assertEqual(result['formal'], 'NOT_RUN')
