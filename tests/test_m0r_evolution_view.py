import unittest,copy,json
from src.m0 import digest
from src.evolution_view_candidate import pack,seek,frame
from tools.experiment_m0r114_evolution import run,load
from src import m0_v19 as w
class EvolutionView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.result=run();cls.a=cls.result['streams']['natural'];cls.b=cls.result['streams']['civil']
    def test_frames_and_support(self):
        self.assertEqual((len(self.a['frames']),len(self.b['frames'])),(15,11));self.assertEqual((self.a['same_tick'],self.b['same_tick']),(2,7));self.assertTrue(all(f['observation'] is None and f['transition'] is None for f in self.b['frames']))
        self.assertIsNone(self.a['frames'][1]['transition']['interval']);self.assertIsNone(self.a['frames'][6]['transition']['interval']);self.assertEqual(sum(len(f['transition']['native']) for f in self.a['frames'][1:]),40)
    def test_civil_water_and_registry(self):
        fs=self.b['frames'];self.assertEqual([fs[j]['civil']['corridor_available'] for j in (3,7,8,9,10)],[True,False,False,True,True]);self.assertEqual(len(fs[7]['civil']['road_cells']),2);self.assertEqual(fs[7]['civil']['registered_use_area_mm2']['farm'],500000);self.assertEqual(fs[10]['civil']['contracts']['cargo']['status'],'DELIVERED')
    def test_exact_seek_and_immutability(self):
        for s in (self.a,self.b):
            p=copy.deepcopy(s['delta']);f=seek(p,3,s['hashes']);self.assertEqual(f,s['frames'][3]);f['cells'].clear();self.assertEqual(p,s['delta']);self.assertEqual(seek(p,3,s['hashes']),s['frames'][3]);self.assertTrue(s['storage_candidate'])
    def test_tamper_rejected(self):
        p=copy.deepcopy(self.a['delta']);h=self.a['hashes'];p[1]['meta']['map']['sea_level_mm']+=1
        with self.assertRaises(ValueError):seek(p,3,h)
        p=copy.deepcopy(self.a['delta']);p[1]['cells']['foreign']={}
        with self.assertRaises(ValueError):seek(p,1,h)
        p=copy.deepcopy(self.a['delta']);p[1]['cells'].pop(next(iter(p[1]['cells'])))
        with self.assertRaises(ValueError):seek(p,1,h)
    def test_missing_and_mixed(self):
        a=self.a['frames'];b=self.b['frames'];h=self.a['hashes'];p=self.a['delta']
        for frames in ([a[0],b[1]],[a[0],a[2]],[a[1],a[0]]):
            with self.assertRaises(ValueError):pack(frames,delta=True)
        with self.assertRaises(ValueError):seek(p[:-1],0,h)
        with self.assertRaises(ValueError):seek(p,-1,h)
        q=copy.deepcopy(p);q[4]['full']=False
        with self.assertRaises(ValueError):seek(q,4,h)
    def test_observation_wrong_world(self):
        s=load('M0R30-source');a=s['base'];o=copy.deepcopy(self.a['frames'][0]['observation']);o['state_sha256']='0'*64
        with self.assertRaises(ValueError):frame(a,w.identity('natural'),digest(a),a,o)
        b=w.genesis();
        with self.assertRaises(ValueError):frame(b,w.identity('civil'),digest(b),b,self.a['frames'][0]['observation'])
