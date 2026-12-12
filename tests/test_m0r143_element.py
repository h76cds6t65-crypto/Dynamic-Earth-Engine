import copy,unittest
from src.m0 import Rejected,MAX
from src.element_cycle_candidate import step
from tools.experiment_m0r143_element import explicit,packet,science

class ElementCycle(unittest.TestCase):
    def test_science(self): self.assertEqual(science()['cases'],202)
    def test_immutable(self):
        a=explicit();b=copy.deepcopy(a);self.assertEqual(step(*a),step(*a,fused=False));self.assertEqual(a,b)
    def test_replay(self):
        a=explicit();s=step(*a)['state']
        for p in (a[1][0],packet(s,'a','air_c','ocean_c',1)):
            with self.assertRaises(Rejected):step(s,[p],1,2)
        with self.assertRaises(Rejected):step(a[0],a[1]+[a[1][0]],0,1)
    def test_no_reuse(self):
        s,p,_,_=explicit();p.append(packet(s,'d','ocean_c','rock_c',1))
        for fused in (False,True):
            with self.assertRaises(Rejected):step(s,p,0,1,fused=fused)
    def test_invalid(self):
        s,p,_,_=explicit()
        for changes in ({'source_owner':'GEO'},{'element':'P'},{'unit':'pmol_species'},{'version':1},{'world':'other'},{'end':2},{'amount':-1},{'amount':True}):
            with self.assertRaises(Rejected):step(s,[dict(p[0],**changes)],0,1)
        with self.assertRaises(Rejected):step(s,[packet(s,'odd','air_n','soil_n',1)],0,1)
    def test_units_and_overflow(self):
        s,_,_,_=explicit();s['stocks']['air_c']=10**12
        self.assertEqual(step(s,[packet(s,'mol','air_c','ocean_c',1,'mol_atom')],0,1)['state']['stocks']['ocean_c'],10**12)
        s['stocks']['ocean_c']=MAX
        for fused in (False,True):
            with self.assertRaises(Rejected):step(s,[packet(s,'overflow','air_c','ocean_c',1)],0,1,fused=fused)
