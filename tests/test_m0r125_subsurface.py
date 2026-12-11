import unittest,random
from copy import deepcopy
from src.m0 import digest
from src.subsurface_view_candidate import aggregate,FIELDS
from tools.experiment_m0r125_subsurface import fixture,science,historical,oracle
class Subsurface(unittest.TestCase):
    def test_science(self):
        v=science();self.assertEqual((len(v['cases']),len(v['historical'])),(200,78))
    def test_unknown_vs_zero(self):
        f,p,e,q=fixture(random.Random(1),2,2);e['layers']['soil_dry_ng']['rows']=[['r0c0',0]];v=aggregate(f,p,2,e,digest(e));l=v['blocks'][0]['subsurface']['soil_dry_ng'];self.assertEqual(l['known_subtotal'],0);self.assertIsNone(l['total']);self.assertGreater(l['unknown_area_mm2'],0)
        e['layers']['soil_dry_ng']['rows']=[];self.assertIsNone(aggregate(f,p,2,e,digest(e))['blocks'][0]['subsurface']['soil_dry_ng']['known_subtotal'])
    def test_binding(self):
        f,p,e,q=fixture(random.Random(2));e['binding']['version']+=1
        with self.assertRaises(ValueError):aggregate(f,p,1,e,digest(e))
        with self.assertRaises(ValueError):aggregate(f,p,1,e,q)
        f['civil']['version']+=1
        with self.assertRaises(ValueError):aggregate(f,digest(f),1)
    def test_bad_rows(self):
        f,p,e,q=fixture(random.Random(3));l=e['layers']['soil_dry_ng']
        for rows in ([['r0c0',1],['r0c0',0]],[['r0c0',-1]],[['bad',1]]):
            l['rows']=rows
            with self.assertRaises(ValueError):aggregate(f,p,1,e,digest(e))
    def test_bad_band(self):
        f,p,e,q=fixture(random.Random(4));l=e['layers']['soil_dry_ng'];l['band_mm']=[0,1000]
        with self.assertRaises(ValueError):aggregate(f,p,1,e,digest(e))
        l['band_mm']=[-1000,0];l['unit']='kg'
        with self.assertRaises(ValueError):aggregate(f,p,1,e,digest(e))
    def test_zoom_return(self):
        f,p,e,q=fixture(random.Random(5),5,7);a=aggregate(f,p,1,e,q);b=aggregate(f,p,3,e,q);oracle(f,e,b);self.assertEqual(a,aggregate(f,p,1,e,q));self.assertEqual((p,q),(digest(f),digest(e)))
    def test_historical_unknown(self):
        for _,f,p in historical():
            a=aggregate(f,p,5);self.assertTrue(all(l['total'] is None and l['band_mm'] is None for b in a['blocks'] for l in b['subsurface'].values()))
    def test_invalid_support(self):
        f,p,e,q=fixture(random.Random(6));f['cells'].pop(next(iter(f['cells'])))
        with self.assertRaises(ValueError):aggregate(f,digest(f),1)
        with self.assertRaises(ValueError):aggregate(f,p,1)
    def test_no_synthetic_to_historical(self):
        from src.subsurface_view_candidate import binding
        _,f,p=next(historical());e=dict(binding=binding(f),kind='synthetic_explicit_stock_fixture',layers={})
        with self.assertRaises(ValueError):aggregate(f,p,1,e,digest(e))
    def test_render(self):
        from tools.render_m0r125_subsurface import example
        from xml.etree import ElementTree as ET
        a=example();self.assertEqual(a,example());root=ET.fromstring(a);self.assertTrue(root.tag.endswith('svg'));self.assertIn('Vertical support unknown',a);self.assertIn('Independent synthetic underground fixture',a);self.assertIn('url(#unknown)',a);self.assertIn('url(#partial)',a)
