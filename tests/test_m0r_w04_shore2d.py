import unittest, math, json
from pathlib import Path
from tools.experiment_m0r82_shore2d import reference, trial, valid, rotate, screen, V, A, W, T

class Shore2D(unittest.TestCase):
    def test_reference_integrals(self):
        for n in (8,16,24):
            for phase in (0.,math.pi/4,math.pi/2):
                _,u,a,e=reference(n,T/2,phase);d=4/n
                self.assertLess(e,1e-10)
                self.assertAlmostEqual(sum(x[0] for x in u)*d*d,V,places=12)
                self.assertAlmostEqual(sum(a)*d*d,math.pi,places=12)
                self.assertAlmostEqual(sum(x[1] for x in u)*d*d,-V*A*W*math.sin(W*T/2+phase),places=12)
                self.assertAlmostEqual(sum(x[2] for x in u)*d*d,V*A*W*math.cos(W*T/2+phase),places=12)
                self.assertTrue(all(0<=x<=1+1e-12 for x in a))
    def test_rotation_reference(self):
        _,a,_,_=reference(16,T/2,0);_,b,_,_=reference(16,T/2,math.pi/2)
        self.assertLess(max(abs(x-y) for v,w in zip(rotate(a,16),b) for x,y in zip(v,w)),1e-12)
    def test_small_run(self):
        r=trial(16,32,0.);self.assertTrue(valid(r));self.assertEqual(len(r['audits']),64)
        self.assertGreater(sum(x['newly_wet'] for x in r['rows']),0)
    def test_unsafe_fixed_step(self):
        r=trial(16,2,0.);self.assertFalse(valid(r));self.assertIn('error',r)
    def test_frozen_gate(self):
        root=Path(__file__).resolve().parents[1]/'evidence/m0r82_raw'
        for i in (0,1):
            r=[json.loads((root/f'phase{i}_{n}.json').read_text()) for n in (16,24,32)]
            self.assertTrue(screen(r));r[-1]['rows'][-1]['vector_l1']=.16;self.assertFalse(screen(r))
