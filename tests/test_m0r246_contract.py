import copy, unittest
from decimal import Decimal
from pathlib import Path
from src import admission_audit as a
from tools import audit_m0r246_contract as c
ROOT=Path(__file__).resolve().parents[1]
class MetricContract(unittest.TestCase):
    def test_real(self):
        r=c.audit(ROOT); self.assertEqual(r['admission'],'BLOCKED'); self.assertEqual(r['formal_E'],{'NOT_RUN':331});self.assertEqual(r['formal_PLAY'],{'NOT_RUN':13});self.assertEqual(r['open_prerequisites'],44);self.assertFalse(r['formal_promotion']); self.assertEqual(r['metrics']['original']['screen'],'FAIL');self.assertEqual(r['metrics']['fine']['screen'],'PASS');self.assertEqual(r['metrics']['split']['screen'],'FAIL'); self.assertEqual(r['metrics']['split_fine']['screen'],'PASS'); self.assertEqual(r['metrics']['dry']['computed'],[0]*6)
    def test_scope(self):
        for key in c.ROWS:
            self.assertEqual(c.request(key,c.identity(key)),key)
            if key!='original':self.assertRaises(a.AuditError,c.request,'original',c.identity(key))
        wrong=c.identity('original'); wrong['formal']='PASS';self.assertRaises(a.AuditError,c.request,'original',wrong)
    def test_threshold(self):
        for mode in (False,True):
            self.assertTrue(c.triple((0,90,100),mode));self.assertFalse(c.triple((0,89,100),mode)); self.assertTrue(c.triple((0,91,100),mode));self.assertFalse(c.triple((100,100,100),mode));self.assertFalse(c.triple((80,90,100),mode))
    def test_bad_mass(self):
        for v in ((1,2,0),(1,-1,2),(1,True,2),(1,2),(1.,2,3)):
            self.assertRaises(a.AuditError,c.triple,v)
        for x in (1.2,True,Decimal('0.0000000000001'),Decimal('-1')):self.assertRaises(a.AuditError,c.ng,x)
        self.assertEqual(c.ng(Decimal('0.000000000001')),1)
    def test_comparator(self):
        for v in c.cases(): self.assertEqual(c.triple(v),c.triple(v,True))
    def test_series(self):
        p=ROOT/'evidence/M1e-alpha5-experiment-run01.json'; rows=c.parse(p.read_bytes())['refinement']; self.assertEqual(len(c.series(rows,(1,2,4,8))),4)
        for field,value in [('factor',3),('dt_ns',7),('steps',0),('solid_residual_ng',1),('side_mm',1),('divisor',8)]:
            bad=copy.deepcopy(rows);bad[1][field]=value;self.assertRaises(a.AuditError,c.series,bad,(1,2,4,8))
