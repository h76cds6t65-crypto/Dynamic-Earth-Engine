import copy,unittest
from src.m0 import Rejected
from src.nutrient_biomass_candidate import step,mass_projection
from tools.experiment_m0r156_biomass import fixture,repin,science
class Biomass(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()),206)
    def test_competition(self):
        s,f=fixture();r=step(s,f);self.assertEqual(r['allocation'],{'a':3,'b':0});self.assertEqual(r['state']['water']['soil'],0)
        self.assertNotIn('plant',r['state']['nutrient']['N'])
    def test_stale_and_duplicate(self):
        s,f=fixture();a=step(s,f)['state']
        with self.assertRaises(Rejected):step(a,f)
        s['nutrient']['N']['plant']=0;repin(s,f)
        with self.assertRaises(Rejected):step(s,f)
    def test_no_same_window(self):
        s,f=fixture();s['nutrient']['P']['soil']=[0,0];f['local']['P']['amend']=5000;repin(s,f);r=step(s,f);self.assertEqual(sum(r['allocation'].values()),0)
        a=r['state'];f['end']=2*10**9;f['local']['P']['amend']=0;repin(a,f);self.assertEqual(sum(step(a,f)['allocation'].values()),3)
    def test_projection_and_support(self):
        self.assertEqual(mass_projection(1,'P'),{'whole_ng':0,'remainder_1000_ng':31});s,f=fixture();f['support']='another'
        with self.assertRaises(Rejected):step(s,f)
    def test_aggregate_overdraw(self):
        s,f=fixture();s['water']['surface']=100;f['rates'].update(infiltration=100,runoff=100);repin(s,f)
        with self.assertRaises(Rejected):step(s,f)
