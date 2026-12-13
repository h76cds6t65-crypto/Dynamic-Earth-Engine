import unittest
from src.m0 import Rejected
from src.packet_reentry_candidate import reach
from src.nutrient_biomass_candidate import PACK
from tools.experiment_m0r226_packet import oracle,cases

class Packet(unittest.TestCase):
    def test_seeded_oracle(self):
        for c in cases():self.assertEqual(reach(*c,modular=True),oracle(*c))
    def test_actual_spacing(self):
        c=(100,10**8,400000,1999993000,PACK['water'],100)
        self.assertEqual(reach(*c,modular=True)['first'],45)
        self.assertEqual(reach(*c[:-1],0,modular=True)['count'],0)
        self.assertEqual(reach(100,10**8,400000,1999993200,PACK['water'],100,modular=True)['first'],38)
        # A hypothetical five-packet batch is a different lattice, not one native packet.
        self.assertEqual(reach(100,10**8,400000,1999993200,5*PACK['water'],100,modular=True)['count'],0)
    def test_scope_reject(self):
        for c in [(1,1,1,0,1,1),(10,10**6,2,21,1,1),(10,10**6,2,1,0,1),(10,10**6,2,1,1,-1),(True,10**6,2,1,1,1)]:
            with self.assertRaises(Rejected):reach(*c,modular=True)
    def test_zero_and_period(self):
        self.assertEqual(reach(1,10**6,0,0,1,1,modular=True)['first'],0)
        self.assertEqual(reach(5,10**6,20,100,10,20,modular=True)['count'],11)
