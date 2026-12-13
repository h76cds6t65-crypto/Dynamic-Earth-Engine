import unittest
from tools.experiment_m0r224_time_bed import *

class TimeBed(unittest.TestCase):
    def test_integral(self):
        for a,b in PAIRS:
            for law in ('quad','reverse'):
                for k in range(4):
                    t0,t1=k*T/4,(k+1)*T/4
                    m=mean_slope(a,b,t0,t1,law)
                    for i,(x,y) in enumerate(zip(exact(a,b,t0,law),exact(a,b,t1,law))):
                        self.assertAlmostEqual(y-x,-G*H*(t1-t0)*m[i],places=15)
    def test_reverse(self):
        a,b=PAIRS[0]
        self.assertEqual(exact(a,b,T,'reverse'),(0.,0.))
        self.assertGreater(hypot(*exact(a,b,T/2,'reverse')),0)
    def test_screen(self):
        rows=[dict(q=q,mode=m,truth=(1.,0.),law='quad',a=(1.,0.)) for m,qs in [('left',[.2,.1,.05]),('mid',[.1,.03,.01])] for q in qs]
        self.assertTrue(screen(rows)['passed']);rows[-1]['q']=.04;self.assertFalse(screen(rows)['passed'])
    def test_real_midpoint(self):
        args,p=fixture(32,'mixed');st=prepare(*args);a,b=PAIRS[0]
        r=run(st,p,a,b,'reverse','mid',2)
        self.assertLessEqual(r['q'],1e-12);self.assertEqual(r['wall']['core_hits'],0)
