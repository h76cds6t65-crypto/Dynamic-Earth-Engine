import copy, unittest
from fractions import Fraction as F
from collections import defaultdict,Counter
from src.terrain_patch_candidate import patch, select
from src.terrain_refine_candidate import vertices, cross, sharp
from src.terrain_normals_candidate import frac
from tools.experiment_m0r67_patch import trial,fixture,mesh,rms


class JointPatch(unittest.TestCase):
    eligible=('r1c1','r1c2','r2c1','r2c2')
    def test_unknown_protected_disconnected_budget(self):
        b=fixture(-240,-120)
        for el,prot,budget in [((),(),4),(self.eligible,self.eligible,4),(self.eligible,(),0)]:
            self.assertIs(patch(b,el,prot,budget,fit='balanced')[0],b)
        self.assertEqual(select(b,('r1c1','r2c2'),(),4),['r1c1'])
        self.assertEqual(select(b,self.eligible,(),1),['r1c1'])
        with self.assertRaises(ValueError): select(b,self.eligible,(),5)
        flat=mesh([[0]*4 for _ in range(4)],1000)
        self.assertIs(patch(flat,self.eligible,fit='balanced')[0],flat)

    def test_independent_exact_geometry(self):
        b=fixture(-240,-120); saved=copy.deepcopy(b)
        for prot in [(),('r2c2',)]:
            c,sel,meta=patch(b,self.eligible,prot,fit='balanced'); self.assertEqual(b,saved)
            self.assertEqual(meta['solver'],'OPTIMAL'); self.assertTrue(meta['moved_shared_edges'])
            self.assertEqual(meta['moved_shared_corners'],int(not prot)); self.assertEqual(meta['shared_edges'],4 if not prot else 2)
            v=vertices(c); old=vertices(b); area=defaultdict(F); vol=defaultdict(F); oriented=Counter(); by=defaultdict(list)
            for f,o in zip(c['faces'],c['owners']):
                A=cross(v,f)[2]/2; self.assertGreater(A,0); area[o]+=A; vol[o]+=A*sum(v[i][2] for i in f)/3; by[o].append(tuple(f))
                for i,j in zip(f,f[1:]+f[:1]): oriented[i,j]+=1
            edges={tuple(sorted(e)) for e in oriented}; self.assertEqual(len(v)-len(edges)+len(c['faces']),1)
            for i,j in edges: self.assertIn((oriented[i,j],oriented[j,i]),((1,1),(1,0),(0,1)))
            for k,o in enumerate(f'r{r}c{col}' for r in range(4) for col in range(4)):
                self.assertEqual(area[o],frac(b['cell_area_mm2'][k])); self.assertEqual(vol[o],frac(b['cell_integral_mm3'][k]))
                if o not in sel:
                    self.assertEqual(by[o],[tuple(f) for f,k in zip(b['faces'],b['owners']) if k==o]); self.assertTrue(all(v[i]==old[i] for f in by[o] for i in f))
            # Independent patch perimeter check: exact old edge and no new vertex on it.
            owners=defaultdict(set)
            for f,o in zip(b['faces'],b['owners']): owners[tuple(sorted(f[:2]))].add(o)
            for (i,j),os in owners.items():
                if os&set(sel) and not(len(os)==2 and os<=set(sel)):
                    self.assertEqual(v[i],old[i]); self.assertEqual(v[j],old[j]); self.assertIn((i,j),edges)
            self.assertLessEqual(len(v)-len(old),20); self.assertLessEqual(len(c['faces'])-len(b['faces']),40)

    def test_control_and_repeat(self):
        b=fixture(360,120); ctrl,sel,_=patch(b,self.eligible)
        self.assertAlmostEqual(rms(b,sel,360,120),rms(ctrl,sel,360,120),places=9)
        self.assertEqual(patch(b,self.eligible,fit='balanced'),patch(b,self.eligible,fit='balanced'))

    def test_gates_and_rollback(self):
        for full in (False,True):
            for a,b in ((-240,-120),(360,120)):
                old=trial(a,b,full); self.assertEqual(old['screen'],'ROLLBACK'); self.assertEqual(old['applied_faces'],64)
                row=trial(a,b,full,balanced=True); expected=full or a<0
                self.assertEqual(row['screen'],'PASS_BOUNDED' if expected else 'ROLLBACK')
                self.assertEqual(row['applied_faces'],row['metrics']['candidate']['faces'] if expected else 64)
                self.assertEqual(all(row['gates'].values()),expected)
