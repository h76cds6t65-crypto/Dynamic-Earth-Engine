import copy,tempfile,unittest
from pathlib import Path
from dataclasses import replace
from src.common_world_snapshot_candidate import view,publication
from tools.experiment_m0r225_snapshot import fixture,points,COORDS,science,state
from tools.experiment_m0r223_common_time import opened

class Snapshot(unittest.TestCase):
    def test_science(self):
        self.assertEqual([x['domains'] for x in science()],[2,4])
    def test_bad_content_and_clock(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                c.advance();t,ds,_=fixture(c,1);before=state(c,w);q=(points(COORDS),)
                bad=dict(ds);bad['d0']=replace(ds['d0'],payload=ds['d0'].payload+' ')
                with self.assertRaises(ValueError):view(c,t,bad,q)
                bad=copy.deepcopy(t);bad['publication']['sequence']=True
                with self.assertRaises(ValueError):view(c,bad,ds,q)
                with self.assertRaises(ValueError):view(c,t,ds,(((0.,0.,0.),),))
                with self.assertRaises(ValueError):view(c,t,ds,q*65)
                self.assertEqual(state(c,w),before)
                c.advance();new,nd,_=fixture(c,2)
                with self.assertRaises(ValueError):view(c,new,ds,q)
    def test_unknown_explicit(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                c.advance();c.advance();t,ds,spec=fixture(c,2);r=view(c,t,ds,(points(COORDS),))
                self.assertIsNone(spec['d1']);self.assertEqual(r['domains']['d1'][0]['points'],(('unknown_support',None),)*len(COORDS))
                self.assertFalse(r['physical_authority']);self.assertEqual(r['elevation_status'],'NOT_ADMITTED')
