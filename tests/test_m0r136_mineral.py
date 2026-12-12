import unittest,copy
from src.mineral_stock_candidate import step,survey,view
from tools.experiment_m0r136_mineral import science

class Mineral(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()),204)
    def test_competition(self):
        s=dict(total=2*10**12,recoverable=10**12,surveyed=10**12);v=step(s,[('b',7*10**11),('a',7*10**11)],750000,0,1)
        self.assertEqual([r['granted_packets']*100 for r in v['rows']],[70*10**12,30*10**12]);self.assertEqual(v['after']['total'],10**12)
    def test_unknown(self):
        a=dict(total=100,recoverable=50,surveyed=None);b=dict(total=200,recoverable=20,surveyed=None)
        self.assertEqual(view('x',a),view('x',b));self.assertIsNone(view('x',a)['known_ore_ng']);self.assertEqual(step(a,[('x',100)],0,0,1)['after'],a)
    def test_survey(self):
        s=dict(total=100,recoverable=60,surveyed=None);v=survey(s,40);self.assertEqual(v,dict(s,surveyed=40));self.assertEqual(view('x',survey(s,0))['known_ore_ng'],0);self.assertIsNone(s['surveyed'])
    def test_invalid(self):
        s=dict(total=100,recoverable=60,surveyed=40)
        for a in [(dict(s,recoverable=101),[],0,0,1),(dict(s,surveyed=61),[],0,0,1),(s,[('a',1),('a',2)],0,0,1),(s,[('a',True)],0,0,1),(s,[],1000001,0,1),(s,[],0,1,1)]:
            with self.assertRaises(ValueError):step(*a)
    def test_immutable(self):
        a=(dict(total=100,recoverable=60,surveyed=40),[('x',10)],123456,0,1);b=copy.deepcopy(a);self.assertEqual(step(*a,integer=False),step(*a,integer=True));self.assertEqual(a,b)
