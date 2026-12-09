import unittest
from dataclasses import replace
from src.seasonal_food_candidate import Village,Parameters,advance,advance_pair
from src.land_cover_candidate import Cell,World,totals
from tools.experiment_m0r41_food import fixture,run,CEILINGS

class SeasonalFood(unittest.TestCase):
    def test_first_season_independent_arithmetic(self):
        initial=fixture(); vs,rows=advance_pair(initial,CEILINGS[0]);a,b=rows
        self.assertEqual([a[k] for k in ('external_harvest_g','grain_consumed_g','grain_after_g','cleared_m2','crop_next_m2','expired_work')],[1000000,1000000,500000,2000,6000,0])
        self.assertEqual([b[k] for k in ('external_harvest_g','grain_consumed_g','shortage_g','grain_after_g','cleared_m2','crop_next_m2')],[500000,600000,600000,0,4000,6000]);self.assertEqual(initial,fixture())
    def test_all_seasons_independent_ledgers(self):
        r=run()
        for i,rows in enumerate(r['seasons']):
            for j,x in enumerate(rows):
                self.assertEqual(x['grain_after_g'],x['grain_before_g']+x['external_harvest_g']-x['grain_consumed_g'])
                self.assertEqual(x['demand_g'],x['grain_consumed_g']+x['shortage_g'])
                self.assertEqual(x['work_supply'],x['harvest_work']+x['clearing_work']+x['expired_work'])
                self.assertEqual(x['standing_g']+x['wood_g']+x['slash_g'],[60000000,80000000][j])
                self.assertEqual(x['forest_m2']+x['crop_next_m2'],10000)
                self.assertLessEqual(x['external_harvest_g'],CEILINGS[i][x['village']])
                self.assertLessEqual(x['harvested_m2'],x['crop_before_m2'])
                if i:self.assertEqual(x['crop_before_m2'],r['seasons'][i-1][j]['crop_next_m2'])
    def test_replay(self):self.assertEqual(run(),run())
    def test_no_adults_no_harvest_or_clearing(self):
        a=replace(fixture()[0],adults=0,grain_g=0);out,r=advance(a,10**9)
        self.assertEqual((r['external_harvest_g'],r['cleared_m2'],r['shortage_g']),(0,0,1000000));self.assertEqual(out.land,a.land)
    def test_no_forest_cannot_clear(self):
        a=Village('A',10,4,World((Cell('x',1,0,1,0,0),)),0);out,r=advance(a,0)
        self.assertEqual(r['cleared_m2'],0);self.assertEqual(r['shortage_g'],1000000)
    def test_ceilings_round_down_no_phantom_grain(self):
        a=fixture()[0];_,r=advance(a,249);self.assertEqual(r['external_harvest_g'],0)
    def test_invalid_atomic(self):
        vs=fixture()
        for bad in ({'A':1,'B':-1},{'A':1},{'A':True,'B':2}):
            with self.assertRaises(ValueError):advance_pair(vs,bad)
            self.assertEqual(vs,fixture())
        with self.assertRaises(ValueError):advance_pair((vs[1],vs[0]),CEILINGS[0])
        with self.assertRaises(ValueError):advance_pair((vs[0],replace(vs[1],season=1)),CEILINGS[0])
        with self.assertRaises(ValueError):Parameters(yield_g_m2=0)
        with self.assertRaises(ValueError):replace(vs[0],adults=11)
    def test_separate_stocks(self):
        a,b=fixture();a=replace(a,grain_g=100000000);b=replace(b,grain_g=0)
        _,rows=advance_pair((a,b),{'A':0,'B':0});self.assertEqual(rows[1]['shortage_g'],1200000);self.assertEqual(rows[0]['cleared_m2'],0)
    def test_zero_crop_clearing_not_harvested(self):
        a=Village('A',2,2,World((Cell('x',1000,1000,0,0,1000000),)),0)
        n,r=advance(a,1000000);self.assertEqual(r['external_harvest_g'],0);self.assertGreater(r['cleared_m2'],0)
        _,s=advance(n,1000000);self.assertGreater(s['external_harvest_g'],0)
    def test_overlap_rejected(self):
        a,b=fixture();b=replace(b,land=a.land)
        with self.assertRaises(ValueError):advance_pair((a,b),CEILINGS[0])
    def test_multiple_cells_and_expiring_work(self):
        a=Village('A',1,1,World((Cell('a',100,100,0,0,1000),Cell('b',100,100,0,0,1000),Cell('c',100,0,0,100,0))),0)
        n,r=advance(a,0);self.assertEqual(r['cleared_m2'],200);self.assertEqual(r['expired_work'],1600)
        self.assertIs(a.land.cells[2],n.land.cells[2]);self.assertEqual(n.land.work_left,0)
        self.assertEqual(totals(n.land)['dry_total_g'],2000)
        _,s=advance(n,0);self.assertEqual(s['work_supply'],2000)
