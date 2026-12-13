import unittest,tempfile,copy
from tools.experiment_m0r250_ingress import fixture,tickets,proposals,C
from src import module_ingress_candidate as m
from src.m0 import Rejected
class Ingress(unittest.TestCase):
    def test_integrated(self):
        with tempfile.TemporaryDirectory() as d: x=fixture(d)
        self.assertEqual(x['rejections'],102)
        self.assertEqual(x['worlds'][0]['stock'],{'water':{'A':69980,'B':30020},'grain':{'A':11996,'B':8004}})
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            h=m.Host(d+'/w.db')
            try:
                ps=proposals(0,0,0);ts=tickets(h,ps);ps[0][1]['module']='bad';self.assertEqual(h.submit('a',0,0,C,ts,1)['version'],1)
                with self.assertRaises(Rejected): h.submit('a',0,0,C,tickets(h,ps),1)
            finally:h.close()
    def test_proof_order(self):
        ps=proposals(0,0,0);self.assertEqual(m.prepare('a',0,0,C,ps),m.prepare('a',0,0,C,list(reversed(ps))))
        self.assertNotEqual(m.prepare('a',0,0,C,ps)[1]['key'],m.prepare('b',0,0,C,ps)[1]['key'])
