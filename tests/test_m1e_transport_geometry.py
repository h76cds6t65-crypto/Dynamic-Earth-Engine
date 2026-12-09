import unittest,random
from src import transport_ring as r
from src.m0 import Rejected
from tools.experiment_transport_geometry import geometry_probe,ring_case

class TransportGeometry(unittest.TestCase):
    def test_ring_reference_random(self):
        rng=random.Random(710)
        for _ in range(100):
            size=rng.randint(3,20); water=rng.randint(2,1000);flux=rng.randrange(1,water);stock=[rng.randrange(10000) for _ in range(size)]
            self.assertEqual(r.evolve(stock,water,flux,8),r.evolve(stock,water,flux,8,indexed=False))
    def test_zero_steps(self):self.assertEqual(r.evolve([0,1,2],8,2,0),((0,1,2),[]))
    def test_uniform(self):self.assertEqual(r.evolve([100]*12,8,2,25)[0],(100,)*12)
    def test_integer_balance(self):
        end,h=r.evolve([1,11,9,0,3],5,2,100)
        self.assertTrue(all(sum(a)==24 and min(a)>=0 for a,_ in h));self.assertEqual(sum(end),24)
    def test_invalid(self):
        for args in [([1,2],4,1,1),([1,2,3],4,4,1),([1,-1,3],4,1,1),([1,2,3],4,1,-1),([1,2,3],4,0,1)]:
            with self.assertRaises(Rejected):r.evolve(*args)
    def test_reference_convergence(self):
        a,b,c=[ring_case(k,True) for k in (32,64,128)]
        self.assertGreater(a['l1'],b['l1']);self.assertGreater(b['l1'],c['l1']);self.assertEqual(c['initial'],c['final'])
    def test_smooth_analytic(self):
        for f in (1,2,4):self.assertLessEqual(geometry_probe(f)['first_face_relative_l1'],1e-8)
    def test_stair_geometry(self):
        a,b=geometry_probe(2),geometry_probe(2,True)
        self.assertEqual(a['initial_water_ng'],b['initial_water_ng']);self.assertEqual(a['initial_solid_ng'],b['initial_solid_ng']);self.assertGreater(b['first_face_relative_l1'],a['first_face_relative_l1'])
    def test_geometry_conservation(self):
        for mode in (True,False):
            a=geometry_probe(2,mode);self.assertEqual(a['water_residual_ng'],0);self.assertEqual(a['solid_residual_ng'],0)
