import unittest
from src import m0_v19 as rt
from src.m0 import Rejected
from src.e016_camera_observer import Observer
from tools.experiment_m0r265_e016 import science,FRAME
from tools.experiment_m0r79_global_local import SOURCE

class E016(unittest.TestCase):
    def test_authority(self):
        x=science()
        self.assertEqual(x['commits'],44)
        self.assertEqual(x['authority_boundaries'],48)
        self.assertEqual(len({v['authority_hash'] for v in x['modes'].values()}),1)
        self.assertTrue(x['negative_control_different'])
    def test_demand_skip_and_invalid_order(self):
        s=rt.genesis('civil');ob=Observer(SOURCE.read_bytes(),s,rt.identity('civil'),FRAME,demand_only=True)
        with self.assertRaises(Rejected):ob.capture(s,['bad'])
        self.assertEqual(ob.capture(s,()),())
        self.assertEqual(ob.publications,0)
        with self.assertRaises(Rejected):ob.capture(s,['globe'])
        with self.assertRaises(Rejected):ob.publisher.read()
