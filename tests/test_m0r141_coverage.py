import unittest
from dataclasses import replace
from src.coverage_candidate import Field,compatible,query
from tools.experiment_m0r141_coverage import science

class Coverage(unittest.TestCase):
    def setUp(self): self.a=Field('synthetic','a'*64,0,'upper','oxygen','pmol','end-stock',(1,1),('world','frame','datum','cell'),0)
    def test_science(self): self.assertGreater(science()['records'],6000)
    def test_zero_missing(self): self.assertEqual(query([self.a],[self.a.key,('missing',)])[0].value,0);self.assertIsNone(query([self.a],[('missing',)])[0])
    def test_mismatch(self):
        self.assertTrue(compatible(self.a,self.a))
        for changes in ({'unit':'ng'},{'quantity':'carbon'},{'time':(2,2)},{'support':('world','frame','datum','other')},{'operator':'interval-total'},{'layer':'lower'},{'case':1},{'pin':'b'*64},{'value':None},{'support':None}): self.assertFalse(compatible(self.a,replace(self.a,**changes)))
    def test_duplicate(self):
        for indexed in (False,True):
            with self.assertRaises(ValueError):query([self.a,self.a],[self.a.key],indexed=indexed)
    def test_invalid(self):
        for changes in ({'value':float('nan')},{'pin':'x'},{'time':(2,1)},{'support':('cell',)},{'case':True}):
            with self.assertRaises(ValueError):replace(self.a,**changes)
