import unittest
from src.m0 import Rejected
from tools.experiment_m0r196_grain import labelled, tagged, control, science


class Grain(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(science()['deposit_nm'], (200000,1))

    def test_bin_donor(self):
        args = tagged(control())
        # Total soil donor is sufficient. Incoming fine rock cannot fund an outgoing deficit.
        args[6]['b'] = (args[5]['soil'][0]+1,args[5]['soil'][1]-1)
        with self.assertRaises(Rejected):
            labelled(*args)

    def test_bad_tags(self):
        args = tagged(control())
        for tags in ({}, dict(args[5], crop=(0,True)), dict(args[5], soil=(0,0))):
            with self.assertRaises(Rejected):
                labelled(*args[:5],tags,args[6])
        for assignments in ({},dict(args[6],d=(0,0)),dict(args[6],a=(1,1))):
            with self.assertRaises(Rejected):
                labelled(*args[:6],assignments)

    def test_empty_pores(self):
        s,g,e,t,u = control()
        r = labelled(*tagged((s,g,e,t,u)))
        self.assertEqual(r['volume_after']['rock']['pore_mm3'], (0,1))
        self.assertEqual(r['volume_before']['deposit']['bulk_mm3'], (0,1))
