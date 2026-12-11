import copy,json,unittest
from fractions import Fraction
from pathlib import Path
from src import archived_transect as t
from tools.experiment_m0r103_transect import run

class Transect(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=json.loads(Path('evidence/M0R30-source.json').read_text());cls.exp=json.loads(Path('evidence/M0R30-experiment.json').read_text())
        cls.rows,cls.events=t.accepted(cls.source,cls.exp)
    def test_archive_coverage(self):
        self.assertEqual(len(self.rows),40);self.assertEqual([e['tick_ns'] for e in self.events],[0,1_000_000_000]);self.assertEqual(self.rows[-1]['end'],3_000_000_000)
    def test_all_cuts_and_aggregation(self):
        x=run(self.source,self.exp);self.assertEqual(len(x['cuts']),18);self.assertEqual(x['row_visits']['membership'],18*x['row_visits']['indexed']);self.assertEqual(x['cuts']['x5']['totals_ng']['water_backward_ng'],83038461122241)
    def test_receipt_tamper_and_duplicate(self):
        for mode in ('tamper','duplicate','wrong_identity','missing'):
            x=copy.deepcopy(self.source)
            if mode=='tamper': x['raw'][1]['receipt']['effects'][0]['accepted'][0]['substeps'][0]['transfers'][0]['amount_ng']+=1
            elif mode=='duplicate':x['raw'][2]=x['raw'][1]
            elif mode=='wrong_identity':x['raw'][1]['receipt']['world']='wrong'
            else:x['raw'].pop()
            with self.assertRaises((ValueError,AssertionError)):t.accepted(x,self.exp)
    def test_direction_and_no_cancellation_of_gross(self):
        def move(a,b,n):return dict(source=a,destination=b,amount_ng=n)
        rows=[dict(start=0,end=100,transfers=[move('r0c4','r0c5',9),move('r1c5','r1c4',7)],sediment_transfers=[move('r0c4','r0c5',3)])]
        out,n=t.observe(rows);r=out['x5'][0];self.assertEqual([r[k] for k in t.FIELDS],[9,7,3,0]);self.assertEqual(t.rate(r,'water'),Fraction(2,100000));self.assertEqual(out,t.observe(rows,False)[0]);self.assertEqual(n,3)
    def test_gap_partial_invalid_cut(self):
        rr=t.observe(self.rows)[0]['x5'];
        for rows,width in [(rr[1:],250_000_000),(rr[:-1],250_000_000),(rr,123),(rr,0)]:
            with self.assertRaises(ValueError):t.aggregate(rows,width)
        for cut in [('x',0),('z',1),('x',True)]:
            with self.assertRaises(ValueError):t.check_cut(cut)
    def test_peak_tie_and_reverse(self):
        a=dict(start_ns=0,end_ns=100,water_forward_ng=0,water_backward_ng=10,sediment_forward_ng=0,sediment_backward_ng=0);b=dict(a,start_ns=100,end_ns=200,water_forward_ng=10,water_backward_ng=0)
        self.assertEqual(t.peak([a,b],'water')['start_ns'],0);self.assertEqual(t.peak([a,b],'water')['signed_kg_s'],[-1,10000]);self.assertEqual(t.rate(t.aggregate([a,b],200)[0],'water'),0)
    def test_invalid_transfer(self):
        for a,b,n in [('r0c0','r0c2',1),('r0c0','r0c1',0),('r0c0','r0c1',True),('r0c0','r10c0',1)]:
            row=dict(start=0,end=1,transfers=[dict(source=a,destination=b,amount_ng=n)],sediment_transfers=[])
            with self.assertRaises(ValueError):t.observe([row])
