import unittest
from dataclasses import replace
from src.land_cover_candidate import Cell,World,convert,totals
from tools.experiment_m0r39_land import fixture,run

class LandCover(unittest.TestCase):
    def test_manual_totals_replay(self):
        a=run();self.assertEqual(a,run());self.assertEqual(a['frames'][-1]['totals'],a['final_expected'])
    def test_exact_area_and_mass_every_transition(self):
        a=run();self.assertTrue(all(f['totals']['area_m2']==160000 and f['totals']['dry_total_g']==1200000000 for f in a['frames']))
    def test_input_immutable(self):
        w=fixture();new,r=convert(w,'r1c0','clear',5000);self.assertEqual(w,fixture());self.assertEqual(r['removed_g'],50000000);self.assertEqual(new.version,1)
    def test_rounding_and_depletion(self):
        w=World((Cell('a',3,3,0,0,10),),work_left=6)
        for _ in range(3):w,r=convert(w,'a','clear',1);self.assertEqual(totals(w)['dry_total_g'],10)
        self.assertEqual(w.cells[0].standing_g,0);self.assertEqual(w.wood_g+w.slash_g,10)
    def test_abandon_no_instant_forest(self):
        w=fixture();n,r=convert(w,'r0c0','abandon',2500);self.assertEqual(n.cells[0].fallow_m2,2500);self.assertEqual(n.cells[0].forest_m2,0);self.assertEqual(r['removed_g'],0)
    def test_reject_atomic(self):
        w=fixture()
        for args in [('bad','clear',1),('r0c0','clear',1),('r1c0','abandon',1),('r1c0','clear',10001),('r1c0','clear',True),('r1c0','clear',0),('r1c0','grow',1)]:
            with self.assertRaises(ValueError):convert(w,*args)
            self.assertEqual(w,fixture())
        with self.assertRaises(ValueError):convert(replace(w,work_left=1),'r1c0','clear',1)
    def test_invalid_state(self):
        for args in [('a',2,1,0,0,0),('a',2,0,2,0,1),('a',2,-1,3,0,0)]:
            with self.assertRaises(ValueError):Cell(*args)
        c=Cell('a',1,1,0,0,0)
        with self.assertRaises(ValueError):World((c,c))
    def test_unchanged_cells_shared(self):
        w=fixture();n,_=convert(w,'r1c0','clear',1);self.assertTrue(all(a is b for a,b in zip(w.cells,n.cells) if a.id!='r1c0'))
