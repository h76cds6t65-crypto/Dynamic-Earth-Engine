import unittest,copy
from src import m0_v19 as v
from src.m0 import Rejected
from src.w04_authority_audit import map_snapshot,audit
from tools.experiment_m0r86_authority import run
class AuthorityAuditTests(unittest.TestCase):
    def setUp(self):
        self.s=v.genesis('natural');self.a,self.r=v.apply('coordinator',v.command('s',0,'step',profile='natural',to=10000000),self.s)
    def test_mapping_no_mutation(self):
        s=copy.deepcopy(self.s);m=map_snapshot(s);self.assertEqual(s,self.s);self.assertTrue(m['grid_exceeds_candidate']);self.assertEqual(m['candidate_status'],'BLOCKED_INCOMPATIBLE');self.assertEqual(len(m['cells']),100)
    def test_committed_profiles(self):
        result=run();self.assertEqual(sum(len(x) for x in result.values()),14);self.assertTrue(all(r['audit']['water_residual_ng']==r['audit']['solid_residual_ng']==0 for rows in result.values() for r in rows))
    def test_receipt_binding(self):
        for k,val in [('tick',0),('version',0),('state_hash','wrong')]:
            r=copy.deepcopy(self.r);r[k]=val
            with self.assertRaises(Rejected):audit(self.s,self.a,r)
    def test_bad_face_and_counter(self):
        for k,val in [('mode','internal'),('destination','r9c9'),('amount_ng',0)]:
            r=copy.deepcopy(self.r);r['effects'][0]['accepted'][0]['substeps'][0]['transfers'][0][k]=val
            with self.assertRaises(Rejected):audit(self.s,self.a,r)
        r=copy.deepcopy(self.r);r['effects'][0]['accepted'][0]['substeps'][0]['rain_ng']+=1
        with self.assertRaises(Rejected):audit(self.s,self.a,r)
    def test_unknown_effect_and_wrong_clock(self):
        r=copy.deepcopy(self.r);r['effects'].append({'module':'unrecognized'})
        with self.assertRaises(Rejected):audit(self.s,self.a,r)
        r=copy.deepcopy(self.r);r['effects'][0]['accepted'][0]['substeps'][0]['start']+=1
        with self.assertRaises(Rejected):audit(self.s,self.a,r)
    def test_coast_gross_and_membership(self):
        a,r=v.apply('coordinator',v.command('c',0,'sea_level',profile='natural',level_mm=1000),self.s)
        self.assertEqual(audit(self.s,a,r)['per_cell'],'EXACT')
        for change in ('gross','duplicate'):
            bad=copy.deepcopy(r);e=bad['effects'][0]
            if change=='gross':e['sea_in_ng']+=1;e['sea_out_ng']+=1
            else:e['inundated'].append(e['inundated'][0])
            with self.assertRaises(Rejected):audit(self.s,a,bad)
