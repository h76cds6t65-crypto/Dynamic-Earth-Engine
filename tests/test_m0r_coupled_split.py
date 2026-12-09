import unittest
from copy import deepcopy
from src.coupled_split_candidate import transport
from src.natural import NS
from tools.experiment_m0r28 import abrupt

class CoupledSplit(unittest.TestCase):
    def fixture(self):
        return ({'a':1000,'b':1000,'z':0},{'a':20,'b':10,'z':0},{'a':1000,'b':1000,'z':0},{'a':700,'b':1200,'z':0},[dict(source='a',destination='b',amount_ng=200,mode='internal'),dict(source='a',destination='z',amount_ng=100,mode='sea-out')],{'z'})
    def run_fixture(self,args,**kw):
        return transport(*args,side_mm=1000,dt_ns=1,faces=(('a','b'),('a','z')),**kw)
    def test_conservation_and_immutability(self):
        a=self.fixture(); old=deepcopy(a); b,s,r=self.run_fixture(a); self.assertEqual(a,old);self.assertEqual(sum(b.values())+sum(s.values())+r['sediment_out_ng'],2030);self.assertGreaterEqual(min(*b.values(),*s.values()),0)
    def test_order_and_cache(self):
        a=self.fixture();result=self.run_fixture(a);a[4].reverse();self.assertEqual(result,self.run_fixture(a,cached=False))
    def test_duplicate_and_wrong_mode_reject(self):
        a=self.fixture();a[4].append(a[4][0]);self.assertRaises(ValueError,self.run_fixture,a);a=self.fixture();a[4][0]['mode']='sea-out';self.assertRaises(ValueError,self.run_fixture,a)
    def test_water_mismatch_reject(self):
        a=self.fixture();a[3]['a']+=1;self.assertRaises(ValueError,self.run_fixture,a)
    def test_dry_and_empty_bed(self):
        a=({'a':0,'b':0,'z':0},{'a':10,'b':0,'z':0},{'a':100,'b':0,'z':0},{'a':0,'b':100,'z':0},[dict(source='a',destination='b',amount_ng=100,mode='internal')],{'z'});b,s,r=self.run_fixture(a);self.assertEqual(s['a'],0);self.assertEqual(sum(b.values())+sum(s.values())+r['sediment_out_ng'],10)
    def test_full_coupled_determinism(self):
        a,b=abrupt(2),abrupt(2,cached=False);self.assertEqual(a['state_hash'],b['state_hash']);self.assertEqual(a['receipt_hash'],b['receipt_hash']);self.assertEqual(a['water_residual_ng'],0);self.assertEqual(a['solid_residual_ng'],0)
