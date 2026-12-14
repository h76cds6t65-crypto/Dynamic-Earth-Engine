import unittest
from tools.m0r268_native_order import science,fixture,source_parts

class NativeOrder(unittest.TestCase):
    def test_matched_order(self):
        s=science();self.assertEqual([x['steps'] for x in s['results']],[4,16]);self.assertEqual(s['early_gap_ng'],11724132406504);self.assertEqual(s['delayed_gap_ng'],14655496060935)
        for row in s['results']:
            for w in row['windows']:
                for name in ('early','delayed'):
                    x=w[name];self.assertEqual(x['export'],x['old_source']+x['new_source'])
                self.assertEqual(w['early']['water'],w['delayed']['water']);self.assertEqual(w['early']['erosion'],w['delayed']['erosion']);self.assertEqual(w['delayed']['new_source'],0)
    def test_accounting(self):
        for _,frames,_ in fixture():
            for f in frames:self.assertEqual(source_parts(f,True),source_parts(f,False))
