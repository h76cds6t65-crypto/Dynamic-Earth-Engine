import unittest,tempfile
from pathlib import Path
from fractions import Fraction as F
from src.deep_frame_reference import *
from tools.experiment_m0r07 import BASE, S, R, graph, clock_trial

class DeepFrameTests(unittest.TestCase):
    def test_billion_year_order_reopen(self):
        with tempfile.TemporaryDirectory() as td:
            r=clock_trial(Path(td)/'time.db')
            self.assertEqual(r[2:4],[(BASE,1),(BASE,2)])
            self.assertEqual(r[4][0]-r[3][0],1_000_000)
    def test_boundaries(self):
        for n in (0,1,BASE,MAX_NS): self.assertEqual(Stamp.decode(*Stamp(EPOCH,n).encode()),Stamp(EPOCH,n))
        for n in (-1,MAX_NS+1,True,1.0):
            with self.assertRaises(ValueError): Stamp(EPOCH,n)
        for n,d in ((0,-1),(MAX_NS,1),(BASE,False)):
            with self.assertRaises(ValueError):Stamp(EPOCH,n).advance(d)
        self.assertEqual(S.advance(1000000).difference(S),1000000)
    def test_clock_reject(self):
        for e,t in [('UTC',S.encode()[1]),(EPOCH,'1'),(EPOCH,'１'*31),(EPOCH,'+'+'0'*30),(EPOCH,'9'*31),(EPOCH,1)]:
            with self.assertRaises(ValueError):Stamp.decode(e,t)
    def test_analytic_velocity(self):
        g=Snapshot(S,{'r':Frame(None),'x':Frame('r',(10,20,30),(4,5,6),((0,-1,0),(1,0,0),(0,0,1)),(0,0,2))})
        self.assertEqual(g.transform('x','r',(2,3,0),(1,2,3),S),((7,22,30),(-2,0,9)))
        self.assertEqual(g.transform('r','x',(7,22,30),(-2,0,9),S),((2,3,0),(1,2,3)))
    def test_rational_rotation(self):
        g=Snapshot(S,{'r':Frame(None),'x':Frame('r',rotation=R)})
        self.assertEqual(g.transform('x','r',(1,0,0),(0,1,0),S),((F(3,5),F(4,5),0),(-F(4,5),F(3,5),0)))
    def test_cosmic_centimetre(self):
        g=graph();a=g.transform('room','cosmic',Z,Z,S)[0];b=g.transform('room','cosmic',(F(1,100),0,0),Z,S)[0]
        self.assertEqual(sum(x*x for x in sub(b,a)),F(1,10000))
        self.assertEqual(g.transform('cosmic','room',b,g.transform('room','cosmic',(F(1,100),0,0),Z,S)[1],S),((F(1,100),0,0),Z))
    def test_all_pair_inverse_composition(self):
        g=graph();p=(F(1,100),2,3);v=(1,2,3)
        for a in g._frames:
            for b in g._frames:
                q=g.transform(a,b,p,v,S)
                self.assertEqual(q,g.transform(a,b,p,v,S,cached=False))
                self.assertEqual(g.transform(b,a,*q,S),(p,v))
                self.assertEqual(q,g.transform('cosmic',b,*g.transform(a,'cosmic',p,v,S),S))
    def test_invalid_graph(self):
        for child in (Frame('x'),Frame('missing'),Frame('r',rotation=((-1,0,0),(0,1,0),(0,0,1))),Frame('r',rotation=((1,1,0),(0,1,0),(0,0,1))),Frame('r',offset=(0.1,0,0))):
            with self.assertRaises(ValueError): Snapshot(S,{'r':Frame(None),'x':child})
        with self.assertRaises(ValueError):Snapshot(S,{'r':Frame(None),'q':Frame(None)})
    def test_snapshot_mismatch_and_immutability(self):
        frames={'r':Frame(None),'x':Frame('r',offset=[1,2,3])};g=Snapshot(S,frames);frames['x'].offset[0]=9
        self.assertEqual(g.transform('x','r',Z,Z,S)[0],(1,2,3))
        with self.assertRaises(AttributeError):g._stamp=S.advance(1)
        with self.assertRaises(TypeError):g._frames['x']=Frame('r')
        with self.assertRaises(ValueError):g.transform('x','r',Z,Z,S.advance(1))
        with self.assertRaises(ValueError):g.transform('bad','r',Z,Z,S)
        with self.assertRaises(ValueError):g.transform('x','r',(0.1,0,0),Z,S)
    def test_sql_rejects_invalid_encodings(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'time.db';clock_trial(path)
            with sqlite3.connect(path) as db:
                for epoch,tick in [('UTC','0'*31),(EPOCH,'0'*30),(EPOCH,'9'*31),(EPOCH,'0'*30+'x')]:
                    with self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO events VALUES(?,?,?)',(epoch,tick,99))
                self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0],6)
