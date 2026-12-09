import unittest,random
from src import sediment_replay as r,coastal_refinement as c
from src.m0 import Rejected
from tools.experiment_sediment_replay import water,run,MODES
class SedimentReplay(unittest.TestCase):
    def test_full_exact(self):
        for f in (2,4):
            initial,bed,raw,_=water(f,4)
            self.assertEqual(run(f,initial,bed,raw,'full'),run(f,initial,bed,raw,'full',legacy=True))
    def test_four_modes(self):
        initial,bed,raw,ledger=water(2,8)
        v={m:run(2,initial,bed,raw,m) for m in MODES}
        self.assertEqual(ledger['water_residual_ng'],0)
        self.assertTrue(all(x['residual_ng']==0 for x in v.values()))
        self.assertEqual(v['full']['gross_erosion_ng'],v['erosion_only']['gross_erosion_ng'])
        self.assertEqual(v['passive_seed']['gross_erosion_ng'],0)
        self.assertEqual(v['settling_seed']['gross_erosion_ng'],0)
        self.assertGreater(v['settling_seed']['gross_deposition_ng'],v['passive_seed']['gross_deposition_ng'])
    def test_dry_deposition(self):
        a='r0c0';b='r0c1';before={a:10,b:0};after={a:0,b:0};m=[dict(source=a,destination=b,amount_ng=10,mode='sea-out')]
        nb,ns,rec=r.transport({a:0,b:0},{a:7,b:0},before,after,m,[b],side_mm=500,dt_ns=1,faces=[(a,b)],erosion=False,settling=False)
        self.assertEqual(rec['sediment_out_ng'],7);self.assertEqual(sum(ns.values()),0)
    def test_invalid_receipt(self):
        initial,bed,raw,_=water(2,1);before,after,moves,sea,faces,side,dt=raw[0];bad=after.copy();bad[next(iter(bad))]+=1
        with self.assertRaises(Rejected):r.transport(bed,dict.fromkeys(bed,0),before,bad,moves,sea,side_mm=side,dt_ns=dt,faces=faces)
        with self.assertRaises(Rejected):r.transport(bed,dict.fromkeys(bed,0),before,after,moves+moves[:1],sea,side_mm=side,dt_ns=dt,faces=faces)
    def test_aggregation(self):
        rng=random.Random(909)
        for f in (2,4,8):
            keys=tuple(f'r{i}c{j}' for i in range(5*f) for j in range(5*f));p=dict(r.parent_index(keys,f));v={k:rng.randrange(10000) for k in keys};out=r.aggregate(v,p)
            self.assertEqual(len(out),25);self.assertEqual(sum(out.values()),sum(v.values()))
            self.assertEqual(dict(r.cached_index(keys,f)),p)
    def test_cross_parent(self):
        p={'a':'x','b':'x','c':'y'};moves=[dict(source=a,destination=b,amount_ng=q) for a,b,q in [('a','b',8),('a','c',3),('b','c',5),('c','b',2)]]
        self.assertEqual(r.faces(moves,p),{'x>y':8,'y>x':2})
    def test_metrics(self):
        self.assertIsNone(r.relative_l1({'a':5},{'b':0}));self.assertEqual(r.relative_l1({'a':1,'b':2},{'a':2,'b':1}),2/3)
    def test_cache_exact(self):
        initial,bed,raw,_=water(2,8)
        for m in MODES:self.assertEqual(run(2,initial,bed,raw,m,cached=True),run(2,initial,bed,raw,m,cached=False))
