import copy, unittest
from src import partition_reference as p, road_natural as h, world_projection as view, spec_precedence as spec
from src.m0 import Rejected
from tools.experiment_m0r06 import grids, worlds, COMBOS, GUIDE

class PartitionTests(unittest.TestCase):
    def test_faces_exact(self):
        for args,paved in grids():
            prior=copy.deepcopy(args);ref=h.relax(*args,paved=paved)
            for parts,workers in COMBOS:
                with self.subTest(size=args[4],parts=parts,workers=workers):
                    self.assertEqual(p.relax(*args,paved=paved,partitions=parts,workers=workers),ref)
            self.assertEqual(args,prior)
    def test_projection_exact(self):
        for s in worlds():
            before=copy.deepcopy(s)
            for parts,workers in COMBOS:self.assertEqual(p.project(s,partitions=parts,workers=workers),view.project(s))
            self.assertEqual(s,before)
    def test_invalid_partition(self):
        args,paved=next(grids())
        for parts,workers in ((0,1),(65,1),(True,1),(1,0),(1,17),(1,True)):
            with self.assertRaises(Rejected):p.relax(*args,paved=paved,partitions=parts,workers=workers)
    def test_input_error(self):
        args,paved=next(grids());args[1].pop(next(iter(args[1])))
        with self.assertRaises(Rejected):p.relax(*args,paved=paved,partitions=2,workers=2)

class PrecedenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.sources=spec.load(GUIDE)
    def test_known_originals(self):
        for k in spec.RULES:
            row=spec.resolve(self.sources,*k)
            self.assertEqual(row['old_text'].encode(),self.sources[k[1]])
            self.assertEqual(row['current_text'].encode(),self.sources[k[2]])
    def test_unknown_topic(self):
        k=next(iter(spec.RULES))
        with self.assertRaises(Rejected):spec.resolve(self.sources,*k[:3],'science')
    def test_reverse_pair(self):
        a,b,c,d=next(iter(spec.RULES))
        with self.assertRaises(Rejected):spec.resolve(self.sources,a,c,b,d)
    def test_tampered(self):
        s=dict(self.sources);s[next(iter(s))]+=b'x'
        with self.assertRaises(Rejected):spec.resolve(s,*next(iter(spec.RULES)))
    def test_missing(self):
        s=dict(self.sources);s.pop(next(iter(s)))
        with self.assertRaises(Rejected):spec.resolve(s,*next(iter(spec.RULES)))
