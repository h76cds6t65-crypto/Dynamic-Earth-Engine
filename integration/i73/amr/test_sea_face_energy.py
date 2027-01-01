# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction as F
import os
from pathlib import Path
import sys
import unittest

from sea_energy import mechanical
from sea_face_energy import check_mesh, current, DT, measure, temporal


def wire(x):
    return [hex(x.numerator),hex(x.denominator)]


def control(states,z,refined=False,tamper=False):
    from src.mixed_exchange_candidate import geometry,multistrip_geometry
    from src.e018_subcycle import uniform_bed_diagnostic,subcycle_bed
    mesh = (multistrip_geometry if refined==8 else geometry)(1,2,1000,{(0,0)} if refined else set())
    check_mesh(mesh)
    ids = [int(k.startswith('r0c1')) for k in mesh.keys]
    wet = tuple(tuple(F(x)*F(a) for x in (*states[i],0)) for i,a in zip(ids,mesh.areas,strict=True))
    bed = tuple(F(z[i]) for i in ids)
    driver = subcycle_bed if refined else uniform_bed_diagnostic
    paid,log = driver(mesh,wet,DT,1,bed,**({'ratio':1} if refined else {}))
    _,_,receipts,_,cfl = log[0]
    faces = [[i,j,list(map(wire,l)),list(map(wire,r))] for i,j,l,r in receipts]
    if tamper:
        next(x for x in faces if x[1] is not None)[3][1] = wire(42)
    cells = []
    for a,b,x,y in zip(mesh.areas,bed,wet,paid,strict=True):
        change = mechanical(y[:3],b,F(a))-mechanical(x[:3],b,F(a))
        cells.append((F(a),b,x[:3],tuple(y[k]-x[k] for k in range(3)),change))
    return measure(mesh,cells,dict(cfl=cfl,faces=faces),{ids.index(1)}),wet,paid


class FaceEnergy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(Path(os.environ['M1_ROOT'])/'I33/positive'))
        cls.addClassCleanup(sys.path.pop,0)

    def test_reflecting_lake_flat_step_exposed(self):
        for z in (0,.5,1,1.5):
            row,x,y = control([(1,0,0),(max(0,1-z),0,0)],[0,z])
            self.assertEqual(x,y)
            self.assertEqual(max(map(abs,row['J'].values())),0)
            self.assertEqual(row['count']['positive'],0)

    def test_mixed_lake_bitwise_failure_reproducer(self):
        # Keep the original strict failure visible. Predict the diagonal
        # pressure imbalance from lengths and normals rounded separately.
        from math import sqrt
        for fan in (4,8):
            leg = F(1) if fan==4 else F(1,2)
            diagonal = F(sqrt(2)*float(leg)/2 if fan==4 else sqrt(.5))
            normal = 1/sqrt(2)
            impulse = abs(F(4.905)*leg - F(4.905*normal)*diagonal*(2 if fan==4 else 1))*DT
            for z in (0,.5,1,1.5):
                row,x,y = control([(1,0,0),(max(0,1-z),0,0)],[0,z],fan)
                self.assertEqual([c[0] for c in x],[c[0] for c in y])
                self.assertNotEqual(x,y)
                self.assertEqual(max(abs(v) for c in y for v in c[1:3]),impulse)
                self.assertEqual([sum(c[i] for c in y) for i in (1,2)],[0,0])
                self.assertGreater(row['J']['change'],0)
                self.assertEqual(row['J']['temporal'],row['J']['change'])
                self.assertEqual(row['J']['interior'],0)

    def test_wetting_front_and_reflection(self):
        row,x,y = control([(1,.1,.05),(0,0,0)],[0,.125])
        self.assertGreater(y[1][0],0)
        self.assertEqual(sum(c[0] for c in y),sum(c[0] for c in x))
        self.assertLess(row['J']['interior'],0)
        self.assertLess(row['J']['wall'],0)
        self.assertGreater(row['J']['temporal'],0)
        self.assertLess(row['J']['change'],0)
        self.assertEqual(row['count']['above_tol'],0)

    def test_constant_flow_and_orientation(self):
        from src.mixed_flux_candidate import Frame
        a,b = (1.,2.,3.),(.75,-.5,1.)
        f,g = Frame(1.,0.),Frame(-1.,0.)
        self.assertEqual(current(a,a,0.,0.,f),(22810.,9810.,0.))
        self.assertEqual(current(a,b,-.25,0.,f),tuple(-x for x in current(b,a,0.,-.25,g)))

    def test_reject_altered_right_pressure_and_dry_momentum(self):
        with self.assertRaisesRegex(ValueError,'sided transfer'):
            control([(1,0,0),(.5,0,0)],[0,.5],tamper=True)
        with self.assertRaisesRegex(ValueError,'invalid dry'):
            temporal(1,(1,0,0),(-1,0,1))

    def test_register_is_credited_once_with_sided_orientation(self):
        from types import SimpleNamespace
        from sea_face_cycle import correction_work
        grid = SimpleNamespace(interface={0:(1,0)},fine=(True,False))
        start = (F(1),F(),F())
        end = (F(2),F(2),F())
        change = mechanical(end,F(),F(1))-mechanical(start,F(),F(1))
        cells = [(F(1),F(),start,(F(),)*3,F()),(F(1),F(),start,(F(1),F(2),F()),change)]
        first,second,wrong = (list(map(wire,a)) for a in [(0,1,0),(1,2,0),(1,3,0)])
        faces = [[0,1,wrong,second]]
        entry = [0,1,0,[first,second],list(map(wire,(1,1,0)))]
        work = correction_work(grid,cells,[entry],faces)
        self.assertEqual(work['coarse_actual'],float(change))
        self.assertEqual(work['provisional']+work['correction'],float(change))
        for bad in ([],[entry,entry],[entry[:4]+[second]]):
            with self.assertRaisesRegex(ValueError,'register'):
                correction_work(grid,cells,bad,faces)

    def test_window_excess_pairing(self):
        from types import SimpleNamespace
        from sea_face_cycle import Trace
        grid = SimpleNamespace(mesh=SimpleNamespace(faces=[(0,1)],keys=['a','b']),
                               fine=[False,False],interface={})
        tr = Trace()
        tr.compare(grid,500000,0,0.01,0.,-1.,-0.01)
        tr.compare(grid,1500000,0,0.02,0.,-1.,-0.01)
        result = tr.diagnostic()
        self.assertEqual(result['by_face_type'],{'coarse':2})
        self.assertEqual(result['paired_above'],1)
        self.assertEqual(result['paired_peak']['start_ns'],1500000)


if __name__=='__main__':
    unittest.main()
