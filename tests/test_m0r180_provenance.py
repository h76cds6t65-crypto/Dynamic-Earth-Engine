import unittest,copy
from src.m0 import digest,Rejected
from src.nutrient_provenance_candidate import propose
from tools.experiment_m0r180_provenance import C,sample,science,negative,checked
class Provenance(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],201)
    def test_negative(self):self.assertEqual(len(negative()),18)
    def test_no_authority(self):
        s,f,d,p=sample();a=checked((s,f,d,p));self.assertFalse(a['authority']);self.assertEqual(digest(s),f['pin'])
    def test_stale_after_proposal(self):
        s,f,d,p=sample();a=propose(C,s,f,d,p)
        with self.assertRaises(Rejected):propose(C,a['result']['proposal'],f,d,p)
    def test_independent_pin(self):
        s,f,d,p=sample();d['source_id']='another';self.assertNotEqual(digest(d),p)
        with self.assertRaises(Rejected):propose(C,s,f,d,p)
    def test_returned_paths_detached(self):
        s,f,d,p=sample();a=propose(C,s,f,d,p);a['pool_paths'][0][0]='changed';self.assertEqual(digest(d),p)
