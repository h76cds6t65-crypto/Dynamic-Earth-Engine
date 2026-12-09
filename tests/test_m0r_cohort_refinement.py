import unittest
import random
from dataclasses import replace
from src.land_cover_candidate import Cell, World, totals
from src.ecological_recovery_candidate import Cohort, Recovery, dry_total, advance
from src.cohort_refinement_candidate import split, merge, age_inventory


def fixture():
    return Recovery(World((Cell('p',10000,6000,2000,2000,60000000),),work_left=5000,version=2),
                    (Cohort('p',0,1200,600000,1),Cohort('p',2,800,800000,2)),2)


def seeded():
    rng=random.Random(480)
    for _ in range(200):
        area=4*rng.randint(1,2000); f=rng.randint(0,area); crop=rng.randint(0,area-f); fallow=area-f-crop
        a=rng.randint(0,fallow); b=fallow-a
        cs=tuple(Cohort('p',v,x,x*rng.randint(4,2000),v+1) for v,x in enumerate((a,b)) if x)
        yield Recovery(World((Cell('p',area,f,crop,fallow,f*10000),),version=2),cs,2)


class CohortRefinement(unittest.TestCase):
    def equal_except_version(self, a,b):
        self.assertEqual(a,replace(b,land=replace(b.land,version=a.land.version)))
    def test_manual(self):
        s=fixture(); n,r=split(s,'p')
        self.assertEqual([c.fallow_m2 for c in n.land.cells],[500]*4)
        self.assertEqual([(c.area_m2,c.dry_g,c.established_periods) for c in n.cohorts],[(300,150000,1),(200,200000,2)]*4)
        self.assertEqual(age_inventory(s.cohorts),age_inventory(n.cohorts))
        self.assertEqual(dry_total(n),61400000)
        m,_=merge(n,r); self.equal_except_version(s,m)
        self.assertEqual(m.land.version,4)
        self.assertEqual(s,fixture())
    def test_nested(self):
        s=fixture(); n,r=split(s,'p'); m,q=split(n,'p/0')
        with self.assertRaises(ValueError): merge(m,r)
        m,_=merge(m,q); z,_=merge(m,r); self.equal_except_version(s,z)
    def test_edited_same_age(self):
        n,r=split(fixture(),'p'); ids={c.id for c in n.land.cells}
        n,receipt=advance(n,dict.fromkeys(ids,1000),frozenset(ids))
        with self.assertRaises(ValueError): merge(n,r)
        m,rec=merge(n,r,acknowledge_loss=True)
        self.assertTrue(rec['cohort_modified'])
        self.assertEqual(age_inventory(n.cohorts),age_inventory(m.cohorts))
        self.assertEqual(dry_total(m),61404000)
        self.assertEqual(m.period,3)
    def test_unequal_age_reject(self):
        s=Recovery(World((Cell('p',16,0,0,16,0),)),(Cohort('p',0,16),))
        n,r=split(s,'p'); n,_=advance(n,{c.id:100 for c in n.land.cells},frozenset({'p/0'}))
        with self.assertRaisesRegex(ValueError,'different age'): merge(n,r,acknowledge_loss=True)
        self.assertEqual([c.established_periods for c in n.cohorts],[1,0,0,0])
    def test_insufficient_and_invalid(self):
        s=Recovery(World((Cell('p',16,0,0,16,0),)),(Cohort('p',0,16,1,1),),1)
        with self.assertRaisesRegex(ValueError,'insufficient'): split(s,'p')
        with self.assertRaises(ValueError): split(s,'missing')
        self.assertEqual(dry_total(s),1)
        n,r=split(fixture(),'p')
        with self.assertRaises(ValueError): replace(r,child_cohorts=())
        with self.assertRaises(ValueError): merge(n,r,acknowledge_loss=1)
    def test_unrelated_and_zero_fallow(self):
        s=fixture(); q=Cell('q',16,16,0,0,16)
        s=replace(s,land=replace(s.land,cells=s.land.cells+(q,)))
        n,r=split(s,'q'); self.assertEqual(n.cohorts,s.cohorts)
        self.assertIs(n.land.cells[0],s.land.cells[0])
        m,_=merge(n,r); self.equal_except_version(s,m)
    def test_seeded(self):
        cases=list(seeded()); self.assertEqual(len(cases),200)
        for s in cases:
            n,r=split(s,'p'); m,_=merge(n,r)
            self.assertEqual(totals(s.land),totals(n.land))
            self.assertEqual(age_inventory(s.cohorts),age_inventory(n.cohorts))
            self.equal_except_version(s,m)
            self.assertEqual(split(s,'p'),(n,r))
