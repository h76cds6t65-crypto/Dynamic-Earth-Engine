import unittest,random,copy
from src.m0 import digest
from src.resource_overlay_candidate import project
from tools.experiment_m0r145_overlay import make,science

class Overlay(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],226)
    def test_hidden_and_right(self):
        a=list(make(random.Random(145),4));r=a[2]['rows'][0];r['stock']=dict(total=100,recoverable=50,surveyed=0);r['right']='granted';a[3]=digest(a[2]);x=project(*a)
        r['stock']=dict(total=0,recoverable=0,surveyed=0);a[3]=digest(a[2]);self.assertEqual(x,project(*a))
    def test_reject(self):
        a=list(make(random.Random(145),4));b=copy.deepcopy(a);b[2]['binding']['version']+=1;b[3]=digest(b[2])
        with self.assertRaises(ValueError):project(*b)
        b=copy.deepcopy(a);b[2]['rows'].append(b[2]['rows'][0]);b[3]=digest(b[2])
        with self.assertRaises(ValueError):project(*b)
        b=copy.deepcopy(a);b[2]['rows'][0]['band_mm']=[0,10000];b[3]=digest(b[2])
        with self.assertRaises(ValueError):project(*b)
        self.assertEqual(a,list(make(random.Random(145),4)))
