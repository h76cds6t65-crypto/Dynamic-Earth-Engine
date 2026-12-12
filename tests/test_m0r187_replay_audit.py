import copy,unittest
from tools.audit_m0r187_replay import original,assemble,exact,MODES
class ReplayAudit(unittest.TestCase):
    def setUp(self):
        _,self.old=original(); self.parts=dict(archive=self.old['archive'],**self.old['runs'])
    def test_exact(self):
        exact(assemble(self.parts,self.old),self.old)
    def test_missing_extra(self):
        for key in self.parts:
            p=dict(self.parts); del p[key]
            with self.assertRaises(ValueError): assemble(p,self.old)
        with self.assertRaises(ValueError): assemble(dict(self.parts,extra=[]),self.old)
    def test_changed(self):
        for key in self.parts:
            p=copy.deepcopy(self.parts)
            if key=='archive': p[key][0]['version']+=1
            else: p[key]['authority']['observations'][0]['hash']='bad'
            with self.assertRaises(ValueError): assemble(p,self.old)
    def test_cross_world(self):
        old=copy.deepcopy(self.old); old['runs']['moving']['authority']['observations'][0]['hash']='bad'
        with self.assertRaises(ValueError): assemble(dict(archive=old['archive'],**old['runs']),old)
