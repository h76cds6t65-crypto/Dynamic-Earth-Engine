import unittest
from src.mixed_exchange_candidate import geometry,rates,advance,run
from tools.experiment_m0r89_exchange import experiment,initial,MASKS,total

class T03(unittest.TestCase):
    def test_complete(self):
        s=experiment();self.assertEqual(s['screen'],'PASS_BOUNDED_FIRST_ORDER_FLAT_EXCHANGE');self.assertEqual(len(s['cases']),16)
        self.assertTrue(all(x['newly_wet']>0 for x in s['cases'] if x['kind']=='dam'))
    def test_unsafe_step(self):
        m=geometry(6,6,500,MASKS['checker']);u=initial(MASKS['checker'],'pulse');a,f=rates(m,u,9.81)
        for dt in (.401/a,0,-1,float('nan')):
            with self.assertRaises(ValueError):advance(m,u,dt,a,f)
        with self.assertRaises(ValueError):advance(m,u,.001,float('nan'),f)
    def test_invalid_states(self):
        m=geometry(2,2,500,set());u=((.1,0,0),)*4
        for a in (((0,1,0),)+u[1:], ((-.1,0,0),)+u[1:], ((.1,float('inf'),0),)+u[1:],u[:-1]):
            with self.assertRaises(ValueError):rates(m,a,9.81)
        for g in (0,-1,float('nan')):
            with self.assertRaises(ValueError):rates(m,u,g)
    def test_wall_and_cell_exchange(self):
        mask=MASKS['strip'];u=initial(mask,'pulse');m,end,t,hist,_=run(6,6,500,mask,u,.12)
        self.assertEqual(t,.12);self.assertTrue(any(v[1]!=0 or v[2]!=0 for *_,tr in hist for i,j,v in tr if j is None))
        self.assertTrue(all(v[0]==0 for *_,tr in hist for i,j,v in tr if j is None))
        self.assertAlmostEqual(total(m,u)[0],total(m,end)[0],places=12)
    def test_cache_and_no_mutation(self):
        mask=MASKS['checker'].copy();u=[list(x) for x in initial(mask,'pulse')];before=[x[:] for x in u];m0=mask.copy()
        a=run(6,6,500,mask,u,.12);b=run(6,6,500,mask,u,.12,cached=False)
        self.assertEqual(a[:4],b[:4]);self.assertEqual(a[4],1);self.assertEqual(b[4],len(b[3]));self.assertGreater(b[4],1)
        self.assertEqual(u,before);self.assertEqual(mask,m0)
    def test_dry(self):
        mask={(0,0)};m=geometry(2,2,501,mask);u=((0.,0.,0.),)*len(m.keys)
        _,v,t,h,_=run(2,2,501,mask,u,.12);self.assertEqual(v,u);self.assertEqual(len(h),1);self.assertEqual(h[0][2],0)
