import unittest
from fractions import Fraction
from tools.experiment_m0r181_admission import science

class AdmissionAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=science()
    def test_terminal_and_native_boundaries(self):
        r=self.result
        self.assertEqual((r['cases'],r['commits'],r['stages'],r['rejections']), (6,12,84,30))
        self.assertEqual(r['decision'],'BLOCKED_ROTATE_M182')
        self.assertTrue(all(x['db_unchanged'] and not x['authority'] and 'terminal' in x['errors']['durable'] for x in r['records']))
    def test_local_not_authority(self):
        r=self.result; self.assertEqual((r['local_hypotheses'],r['positive_hypotheses']),(3,1))
        for x in r['records']:
            if x['event'] is None:
                self.assertIsNone(x['deficit']['hypothesis']['legacy_interval'])
                q=x['deficit']['hypothesis']; self.assertEqual(Fraction(q['deficit_ppm_num'],q['deficit_ppm_den']),Fraction(5000017,25) if x['case']==4 else Fraction(2000007,10))
                self.assertIn('explicit deficit',x['errors']['rational_deficit'])
            else:
                self.assertEqual(x['event'],x['deficit']['existing_event'])
                self.assertFalse(any(x['local_proposal']['residual'].values()))
