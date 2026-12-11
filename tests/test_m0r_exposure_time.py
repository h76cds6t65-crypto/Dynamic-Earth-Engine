import unittest,copy
from src.exposure_time_candidate import summarize
from tools.experiment_m0r120_exposure import science
class Exposure(unittest.TestCase):
    def setUp(self):self.a=(('a',),1,1,1,'fixture',0,10)
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_gap(self):
        r=summarize(*self.a,[('a',0,2,1000,1000,'fixture'),('a',5,10,1000,1000,'fixture')])['cells']['a'];self.assertEqual(r['cumulative'],[7,10]);self.assertEqual(r['longest'],[5,10]);self.assertEqual(r['ending'],[5,10]);self.assertEqual(r['ns']['missing'],3)
    def test_threshold_and_dry_break(self):
        r=summarize(*self.a,[('a',0,2,0,999,'fixture'),('a',2,4,0,1000,'fixture'),('a',4,7,1000,1000,'fixture'),('a',7,10,0,0,'fixture')])['cells']['a'];self.assertEqual(r['cumulative'],[3,5]);self.assertEqual(r['longest'],[3,5]);self.assertEqual(r['ending'],[0,0])
    def test_invalid(self):
        for rows in [[('a',0,5,0,1,'foreign')],[('b',0,5,0,1,'fixture')],[('a',0,5,2,1,'fixture')],[('a',0,5,0,1,'fixture'),('a',4,6,0,1,'fixture')],[('a',0,11,0,1,'fixture')],[('a',0,5,False,1,'fixture')]]:
            with self.assertRaises(ValueError):summarize(*self.a,rows)
    def test_order_and_immutable(self):
        rows=[('a',0,2,0,999,'fixture'),('a',2,10,1000,1000,'fixture')];before=copy.deepcopy(rows);self.assertEqual(summarize(*self.a,rows,indexed=False),summarize(*self.a,list(reversed(rows)),indexed=True));self.assertEqual(rows,before)
    def test_unknown_and_zero(self):
        r=summarize(*self.a,[])['cells']['a'];self.assertEqual(r['ns']['missing'],10);self.assertEqual(r['longest'],[0,10]);self.assertEqual(r['cumulative'],[0,10]);r=summarize(('a',),1,1,0,'fixture',0,10,[('a',0,5,0,0,'fixture'),('a',5,10,1,1,'fixture')]);self.assertEqual(r['cells']['a']['cumulative'],[5,5])
