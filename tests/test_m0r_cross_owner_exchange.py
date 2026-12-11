import unittest,copy,random
from dataclasses import replace
from src.m0 import Rejected,MAX
from src.cross_owner_exchange_candidate import Field,Registry,compile_batch
from tools.experiment_m0r119_exchange import fixture,science

class CrossOwner(unittest.TestCase):
    def setUp(self):self.a=fixture(random.Random(119));self.reg,self.s,self.p,*self.tail=self.a
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_identity_and_unit(self):
        for k,v in [('world','foreign'),('version',-1),('start',-1),('end',-1),('support','foreign'),('source_owner','MAP'),('target_owner','MAP'),('unit','J' if self.p[0]['unit'] in ('ng','g','kg') else 'kg'),('amount',True),('target','unknown')]:
            with self.subTest(k=k),self.assertRaises(Rejected):compile_batch(self.reg,self.s,[dict(self.p[0],**{k:v})],*self.tail)
    def test_registry_and_basis(self):
        with self.assertRaises(Rejected):Registry(self.reg.rows+(self.reg.rows[0],))
        with self.assertRaises(Rejected):Registry((replace(self.reg.rows[0],unit='J'),))
        rows=tuple(replace(r,basis='other') if r.path==self.p[0]['target'] else r for r in self.reg.rows)
        with self.assertRaises(Rejected):compile_batch(Registry(rows),self.s,[self.p[0]],*self.tail)
        with self.assertRaises(Rejected):compile_batch(self.reg,self.s,[dict(self.p[0],target='energy/1',target_owner='HYD')],*self.tail)
    def test_duplicate_overflow_and_stock(self):
        p=self.p[0]
        for packets in ([p,p],[dict(p,amount=MAX,unit='kg')],[dict(p,amount=self.s[p['source']]+1,unit='ng')]):
            with self.assertRaises(Rejected):compile_batch(self.reg,self.s,packets,*self.tail)
    def test_no_same_window_spending(self):
        a,b=self.p[:2];self.assertEqual(a['target'],b['source']);s=dict(self.s);s[b['source']]=0
        with self.assertRaises(Rejected):compile_batch(self.reg,s,[dict(a,amount=10,unit='ng'),dict(b,amount=1,unit='ng')],*self.tail)
    def test_immutable_and_unit_equivalence(self):
        p=self.p[0];s=dict(self.s);s[p['source']]=10**12;packet=dict(p,amount=1,unit='kg');before=copy.deepcopy((s,packet));r=compile_batch(self.reg,s,[packet],*self.tail)
        self.assertEqual((s,packet),before);self.assertEqual(r,compile_batch(self.reg,s,[dict(packet,amount=1000,unit='g')],*self.tail,indexed=False));self.assertEqual(r['ledgers']['water']['outgoing'][p['source']],10**12)
