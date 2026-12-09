import unittest
from dataclasses import replace
from src.civilization_coupling_candidate import Request, genesis, step
from src.trade_candidate import Route
from src.seasonal_food_candidate import Parameters
from src.population_food_candidate import season
from tools.experiment_m0r41_food import fixture
from tools.experiment_m0r44_population import EVENTS, CEILINGS

REQ = Request('cargo-1','A','B',300000)


def run(trade=True):
    s=genesis(fixture(), (Route('A','B',300000,2),))
    results=[]
    for i in range(3):
        s,r=step(s,EVENTS if i==0 else (), (REQ,) if trade and i==0 else (), CEILINGS)
        results.append(r)
    return s,results


class Coupling(unittest.TestCase):
    def test_preregistered_fixture(self):
        s,rows=run(); a,b=rows[0]['villages']
        self.assertEqual([a[k] for k in ('work_supply','harvest_work','clearing_work','transport_work','crop_next_m2')],[6000,4000,1700,300,4850])
        self.assertEqual([r['villages'][1]['shortage_g'] for r in rows],[700000,800000,500000])
        self.assertEqual([r['in_transit_g'] for r in rows],[300000,0,0])
        self.assertEqual([r['villages'][1]['arrived_g'] for r in rows],[0,300000,0])
        self.assertEqual([r['villages'][1]['shortage_g'] for r in run(False)[1]],[700000,800000,800000])
        for r in rows:
            self.assertEqual(r['grain_residual_g'],0)
            for v in r['villages']:
                for k in ('population_residual','adult_residual','allocation_residual_g','grain_residual_g','work_residual','area_residual_m2','forest_dry_residual_g','demand_residual_g'):
                    self.assertEqual(v[k],0)
        self.assertEqual(run(),run())
    def test_no_trade_equivalence(self):
        old=fixture(); s=genesis(old,())
        for i in range(3):
            e=EVENTS if i==0 else ()
            old,r=season(old,e,CEILINGS)
            s,rc=step(s,e,(),CEILINGS)
            self.assertEqual(old,s.villages)
            for a,b in zip(r,rc['villages']):
                self.assertEqual(a,{k:b[k] for k in a})
    def test_retry_and_conflict(self):
        g=genesis(fixture(),(Route('A','B',300000,2),))
        s,r=step(g,EVENTS,(REQ,REQ),CEILINGS)
        self.assertEqual((s,r),step(g,EVENTS,(REQ,),CEILINGS))
        self.assertEqual(step(s,(),(REQ,),CEILINGS),step(s,(),(),CEILINGS))
        with self.assertRaises(ValueError): step(s,(),(replace(REQ,grams=1),),CEILINGS)
    def test_budget_and_stock_atomic(self):
        g=genesis(fixture(),(Route('A','B',1000000,1),))
        with self.assertRaises(ValueError): step(g,(),(replace(REQ,grams=500001),),CEILINGS)
        with self.assertRaises(ValueError): step(g,(),(REQ,),CEILINGS,Parameters(work_per_adult=1))
        self.assertEqual(g,genesis(fixture(),g.routes))
    def test_arrival_not_double_counted(self):
        s,rows=run()
        self.assertEqual(rows[0]['opening_total_g'],600000)
        self.assertEqual(rows[-1]['closing_total_g'],sum(v.grain_g for v in s.villages))
        self.assertEqual(rows[-1]['closing_total_g'],600000+sum(r['external_harvest_g']-r['consumed_g'] for r in rows))
    def test_transport_reduces_harvest(self):
        g=genesis(fixture(),(Route('A','B',300000,2),))
        p=Parameters(work_per_adult=100)
        s,r=step(g,(),(REQ,),CEILINGS,p)
        a=r['villages'][0]
        self.assertEqual([a[k] for k in ('work_supply','transport_work','harvest_work','external_harvest_g','clearing_work')],[400,300,100,25000,0])
        _,r=step(s,(),(),CEILINGS,p)
        self.assertEqual(r['villages'][0]['harvest_work'],400)
        self.assertEqual(r['villages'][0]['transport_work'],0)
    def test_registry(self):
        with self.assertRaises(ValueError): genesis((replace(fixture()[0],season=1),fixture()[1]),())
        with self.assertRaises(ValueError): genesis(fixture(),(Route('A','C',1,1),))
