import unittest
from src.trade_candidate import Route, genesis, dispatch, advance, total


def fixture():
    return genesis({'A':500000,'B':0},{'A':300,'B':300},(Route('A','B',300000,2),Route('B','A',300000,1)))


def scenario():
    s=fixture(); states=[s]
    for id,g in [('x',200000),('y',100000)]:
        s,_=dispatch(s,id,'A','B',g); states.append(s)
    s,_=advance(s); states.append(s)
    s,_=dispatch(s,'z','A','B',200000); states.append(s)
    for _ in range(2):
        s,_=advance(s); states.append(s)
    return states


class Trade(unittest.TestCase):
    def test_schedule(self):
        states=scenario()
        self.assertEqual([dict(s.stocks)['B'] for s in states],[0,0,0,0,0,300000,500000])
        self.assertEqual([s.tick for s in states],[0,0,0,1,1,2,3])
        self.assertTrue(all(total(s)==500000 for s in states))
        self.assertEqual(states,scenario())
    def test_replay_and_conflict(self):
        s,q=dispatch(fixture(),'x','A','B',200000)
        self.assertEqual(dispatch(s,'x','A','B',200000),(s,q))
        for _ in range(2): s,_=advance(s)
        self.assertEqual(dispatch(s,'x','A','B',200000),(s,q))
        with self.assertRaises(ValueError): dispatch(s,'x','A','B',1)
        self.assertEqual(dict(s.stocks)['B'],200000)
    def test_capacity_stock_and_work(self):
        s=scenario()[2]
        with self.assertRaisesRegex(ValueError,'capacity'): dispatch(s,'extra','A','B',1)
        with self.assertRaisesRegex(ValueError,'stock'): dispatch(s,'extra','A','B',200001)
        s=genesis({'A':5000,'B':0,'C':0},{'A':2,'B':0,'C':0},(Route('A','B',5000,1),Route('A','C',5000,1)))
        s,_=dispatch(s,'1','A','B',1001)
        with self.assertRaisesRegex(ValueError,'work'): dispatch(s,'2','A','C',1)
        s,_=advance(s); s,_=dispatch(s,'2','A','C',1)
        self.assertEqual(total(s),5000)
    def test_reverse_and_no_duplicate_arrival(self):
        s=scenario()[-1]; s,_=dispatch(s,'back','B','A',300000)
        s,a=advance(s); self.assertEqual(len(a),1)
        s,a=advance(s); self.assertEqual(a,())
        self.assertEqual(dict(s.stocks),{'A':300000,'B':200000})
    def test_history_bound(self):
        s=genesis({'A':128,'B':0},{'A':128,'B':0},(Route('A','B',128,1),))
        for i in range(128): s,_=dispatch(s,str(i),'A','B',1)
        with self.assertRaisesRegex(ValueError,'history'): dispatch(s,'extra','A','B',1)
        self.assertEqual(dispatch(s,'0','A','B',1)[0],s)
    def test_invalid(self):
        for g in (0,-1,True,1.2):
            with self.assertRaises(ValueError): dispatch(fixture(),'x','A','B',g)
        with self.assertRaises(ValueError): Route('A','A',1,1)
        with self.assertRaises(ValueError): Route('A','B',1,0)
        with self.assertRaises(ValueError): genesis({'A':1},{'B':1},())
        with self.assertRaises(ValueError): dispatch(fixture(),'x','A','C',1)
