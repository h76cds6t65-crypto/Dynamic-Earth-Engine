import unittest, random
from src.wet_footprint import Footprint,summarize
class FootprintTests(unittest.TestCase):
    def test_threshold(self):
        f=Footprint(['a','b','c'],1,1,dict(a=0,b=1000,c=999),[])
        g=f.observe(dict(a=1,b=1000,c=999),[])
        self.assertEqual(f.cells(g[0]['all_wet']),['a','b','c']); self.assertEqual(f.cells(g[1]['all_wet']),['b'])
        self.assertEqual(f.cells(g[0]['newly_wet']),['a'])
    def test_sea_separate(self):
        f=Footprint(['a','b'],1,1,dict(a=0,b=1000),['b'])
        g=f.observe(dict(a=1000,b=0),['a'])[1]
        self.assertEqual(f.cells(g['newly_wet']),['a']);self.assertEqual(g['current_nonsea_wet'],0);self.assertEqual(f.cells(g['baseline_land_now_sea']),['a'])
    def test_invalid(self):
        f=Footprint(['a'],1,1,{'a':0},[])
        for w,s in [({'a':-1},[]),({'a':True},[]),({'b':0},[]),({'a':0},['b']),({'a':0},['a','a'])]:
            with self.assertRaises(ValueError): f.observe(w,s)
    def test_union_and_same_tick(self):
        f=Footprint(['a','b'],2,1,dict(a=0,b=0),[])
        a=f.observe(dict(a=1,b=0),[]); b=f.observe(dict(a=0,b=1),[])
        s=summarize([(0,0,a),(1,0,b)],2)[0]['newly_wet'];self.assertEqual((s['peak_area_mm2'],s['union_area_mm2'],s['peak_versions_ticks']),(2,4,[[0,0],[1,0]]))
        for bad in [[(0,0,a),(0,0,b)],[(0,1,a),(1,0,b)],[(0,0,a),(2,0,b)]]:
            with self.assertRaises(ValueError): summarize(bad,2)
    def test_seeded(self):
        rng=random.Random(104); ids=[str(i) for i in range(32)]
        for _ in range(100):
            base={k:rng.randrange(110000) for k in ids}; sea=rng.sample(ids,8); f=Footprint(ids,1,1,base,sea)
            w={k:rng.choice([0,1,999,1000,10000,100000,rng.randrange(110000)]) for k in ids}; sea=rng.sample(ids,8)
            self.assertEqual(f.observe(w,sea),f.reference(w,sea))
