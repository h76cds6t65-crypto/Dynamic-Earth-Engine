import unittest
from src.versioned_spherical_support_candidate import declare,expected,report
from tools.experiment_m0r214_support import science,controls,case,Z

class VersionedSupport(unittest.TestCase):
    def test_science(self):
        r=science();self.assertEqual(r['counts']['cases'],89);self.assertEqual(len(r['version_histories']),12)
    def test_rejections(self):self.assertEqual(controls(),32)
    def test_unknown_not_outside(self):
        a=case((0,2000,0,2000),Z,0.);p=((-1.,0.,0.),);d=declare(a[0],a);u=declare(a[0]);
        self.assertEqual(report(((d,expected(d),p),))['frames'][0]['points'],(('outside_declared_support',()),))
        self.assertEqual(report(((u,expected(u),p),))['frames'][0]['points'],(('unknown_support',None),))
    def test_input_detached(self):
        a=case((0,2000,0,2000),Z,0.);d=declare(a[0],a);p=((1.,0.,0.),);req=((d,expected(d),p),);r=report(req);a[2].clear();self.assertEqual(report(req),r)
