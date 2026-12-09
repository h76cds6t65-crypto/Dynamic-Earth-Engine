import unittest
from fractions import Fraction as F
from pathlib import Path
from dataclasses import replace
from tempfile import TemporaryDirectory
from src.macro_flow_comparison import Run,load,split,fit,evaluate,metrics,quantile,FT
from tools.experiment_m0r33 import run

DATA=Path(__file__).resolve().parents[1]/'content/observations/usgs1592a_runs.csv'
class MacroFlow(unittest.TestCase):
    def setUp(self):
        self.rows=load(DATA); self.train,self.test,self.unsupported=split(self.rows); self.width=F('3.5')*FT
    def test_intake_and_units(self):
        self.assertEqual((len(self.train),len(self.test),len(self.unsupported)),(12,12,25))
        self.assertEqual(self.rows[0].q,F('1.21')*FT**3)
        self.assertEqual(self.rows[0].depth,F('.300')*FT)
        self.assertEqual(self.rows[0].slope,F('3.799')/10000)
    def test_partition_and_no_leakage(self):
        n=fit(self.train,self.width)
        changed=tuple(replace(r,q=r.q*2) if r.run>12 else r for r in self.rows)
        self.assertEqual(n,fit(split(changed)[0],self.width))
        with self.assertRaises(ValueError): fit(self.train+self.test,self.width)
        with self.assertRaises(ValueError): evaluate(self.unsupported,self.width,n)
    def test_exact_pair_and_failure(self):
        m=metrics([1.,2.,3.],[1.,2.,3.]); self.assertEqual(m['nrmse_percent'],0); self.assertEqual(m['bias_percent'],0)
        m=metrics([1.,2.,3.],[2.,4.,6.]); self.assertEqual(m['bias_percent'],100); self.assertEqual(m['p90_abs_relative_percent'],100)
        for o,p in [([0.],[1.]),([1.],[float('nan')]),([1.,2.],[1.]),([1.],[-1.])]:
            with self.assertRaises(ValueError): metrics(o,p)
    def test_quantile(self):
        self.assertEqual(quantile([4.,1.,2.,3.],.5),2.5)
        self.assertAlmostEqual(quantile([1.,2.,3.,4.],.9),3.7)
    def test_invalid_intake(self):
        with self.assertRaises(ValueError): replace(self.rows[0],froude=F(2))
        with self.assertRaises(ValueError): split(self.rows+self.rows[:1])
        with TemporaryDirectory() as d:
            p=Path(d)/'bad.csv'; lines=DATA.read_text().splitlines(); p.write_text('\n'.join(lines+[lines[1]])+'\n')
            with self.assertRaises(ValueError): load(p)
    def test_frozen_evaluation(self):
        x=run(); self.assertTrue(x['evaluation']['metrics']['screen_pass']); self.assertFalse(x['stipulated_baseline']['metrics']['screen_pass'])
        self.assertEqual(x['calibration']['roughness_n'],x['evaluation']['roughness_n'])
        self.assertEqual(x['L4'],'NOT_RUN'); self.assertEqual(x['activation'],'NOT_ACTIVATED')
        self.assertEqual(x,run())
