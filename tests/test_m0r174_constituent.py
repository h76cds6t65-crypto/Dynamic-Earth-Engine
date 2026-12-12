import unittest,copy
from src.m0 import digest,Rejected
from src.staged_constituent_candidate import step,declaration
from tools.experiment_m0r174_constituent import fixture,check,science,controls
from src.estuary_interface_candidate import FIELDS

class Constituents(unittest.TestCase):
    def test_science(self):
        a=science();self.assertEqual(a['cases'],108);self.assertEqual(a['rejected'],24);self.assertGreater(a['runoff'],1);self.assertGreater(a['infiltration'],1)
    def test_dilution(self):
        a=check(fixture(mode='dilution'))['result'];self.assertEqual(a['terminal_receipt']['transfer']['heat_nj'],61);self.assertEqual(a['state']['river_known']['heat_nj'],62)
    def test_full_and_zero(self):
        for mode in ('zero','full','dry','one','zero_components','dry_incoming'):
            args=fixture(mode=mode);a=check(args)['result'];s=args[1]
            if mode in ('full','one'):self.assertEqual(a['state']['river_known'],dict.fromkeys(FIELDS[1:],0))
            if mode in ('zero','dry'):self.assertEqual(a['state']['ocean'],s['ocean'])
    def test_rejections(self):self.assertEqual(controls(),24)
    def test_isolation(self):
        args=fixture();s=copy.deepcopy(args[1]);a=step(*args);a['state']['river_known']['heat_nj']=0;self.assertEqual(args[1],s);self.assertNotEqual(step(*args)['state']['river_known']['heat_nj'],0)
    def test_foreign_pin(self):
        b,s,f,d,p=fixture();z=copy.deepcopy(s);z['river_known']['heat_nj']+=1
        ff=dict(f,pin=digest(z))
        with self.assertRaises(Rejected):step(b,z,ff,d,p)
        self.assertNotEqual(digest(declaration(b,z)),p)
