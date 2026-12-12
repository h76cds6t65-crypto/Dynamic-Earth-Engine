import unittest
from tools.audit_m0r177_regression import completed_log,coverage

GOOD='test_a (m.C.test_a) ... ok\ntest_b (m.C.test_b) ... ok\n\n----------------------------------------------------------------------\nRan 2 tests in 0.001s\n\nOK\n'
class RegressionAudit(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(completed_log(GOOD),(['m.C.test_a','m.C.test_b'],'0.001'))
    def test_partial_and_failure(self):
        for bad in (GOOD.split('Ran ')[0],GOOD.replace('OK','FAILED'),GOOD.replace('... ok','... FAIL',1),GOOD.replace('Ran 2','Ran 3')):
            with self.subTest(bad=bad),self.assertRaises(ValueError):completed_log(bad)
    def test_duplicate_foreign_method(self):
        for bad in (GOOD.replace('test_b','test_a'),GOOD.replace('m.C.test_b','m.C.test_c')):
            with self.assertRaises(ValueError):completed_log(bad)
    def test_coverage(self):
        for a,b,expected in [(['a','b'],['b','a'],True),(['a','b'],['a','c'],False),(['a','b'],['a'],False),(['a','a'],['a','a'],False),(['a','b'],['a','b','b'],False),(['a'],['b'],False)]:
            for indexed in (True,False):self.assertEqual(coverage(a,b,indexed=indexed),expected)
