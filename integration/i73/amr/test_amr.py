"""Small deterministic integration and failure controls using verified I73 inputs."""
from contextlib import closing
from copy import deepcopy
from fractions import Fraction as F
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from coastal_amr import CoastalAMR
from worker import Bridge

ROOT = Path(os.environ['M1_ROOT']).resolve()
coast = CoastalAMR(ROOT,1)
from bounded import SUB, MOM
from src import e018_subcycle as fv
from src.r02_epoch_ledger import Ledger,pin,token,canonical
from src.r02_joint_checkpoint import wire
from transfer import debts,quadrants,remap,restrict,split_row
from window import HydroWindow,reflux


def transition(m,s,mask):
    return m(s,'remap',dict(opening=pin(s),mask=mask))[0]


class Remap(unittest.TestCase):
    def test_three_native_resolutions(self):
        for f in (1,2,4):
            m = coast if f==1 else CoastalAMR(ROOT,f)
            a = m.initial
            cut = 5*f//2
            mask = [[0,0],[1,cut-1],[2,cut]]
            b = transition(m,a,mask)
            c = transition(m,b,[])
            self.assertEqual(len(b['physical']['stocks']),25*f*f+21)
            self.assertEqual(canonical(c['physical']),canonical(a['physical']))
            self.assertEqual((c['epoch'],c['tick']),(2,0))
            self.assertEqual(len(quadrants(1000//f)),4)

    def test_layer_order_tag_capacity_and_pore(self):
        m = coast
        a = deepcopy(m.initial)
        g = m.grid(frozenset())
        h = m.grid(frozenset({(2,2)}))
        name = g.groups[12][0]
        i = g.index[name]
        x,bed = g.model.validate(a['physical'])
        active,under,pore = bed[i]
        def mixed(group):
            q = group[0][1]/4
            return ((0,q),(2,q),(1,q),(0,q))
        layers = (mixed(active),mixed(under),pore)
        a['physical']['layers'][i] = wire(layers)
        # Capacity, geometry, sea classification and active target still validated.
        m.base.validate(a['physical'])
        b = transition(m,a,[[2,2]])
        self.assertEqual(transition(m,b,[])['physical'],a['physical'])
        rows = {k:F(1,8) for k in h.groups[12]}
        origin = ((F(2),F(-3,8),F(5,16),F(2,3)),layers,[127,65])
        tiles = split_row(origin,rows)
        self.assertEqual(restrict(tiles,rows),origin)
        k = next(iter(tiles))
        for column in ('layers','pore','carbon','momentum'):
            corrupt = deepcopy(tiles)
            y,(u,v,p),tag = corrupt[k]
            if column=='layers':
                u = tuple(reversed(u))
            elif column=='pore':
                p -= F(1,10**14)
            elif column=='carbon':
                # Preserve total but change spatial support.
                tag[0] -= 1
                corrupt[list(rows)[-1]][2][0] += 1
            else:
                y = (y[0],y[1]+F(1,MOM),*y[2:])
            corrupt[k] = y,(u,v,p),tag
            with self.assertRaisesRegex(ValueError,'lossy'):
                restrict(corrupt,rows)
        with self.assertRaisesRegex(ValueError,'integer child capacity'):
            split_row(((F(1),F(0),F(0),F(1,10**12)),layers,[1,1]),rows)

    def test_directed_feedback_and_overflow(self):
        a = coast.grid(frozenset())
        b = coast.grid(frozenset({(2,2)}))
        state = deepcopy(coast.initial['physical'])
        state['debts'] = {k:SUB-1 for k in a.model.allowed_debts}
        close,rc = remap(a,b,state)
        self.assertTrue(rc['feedback'])
        self.assertEqual(sum(state['debts'].values()),sum(close['debts'].values()))
        self.assertEqual(remap(b,a,close)[0],state)
        inside = next(v for k,v in b.debtmap.items() if len(k)==5)
        with self.assertRaisesRegex(ValueError,'unmapped'):
            debts(b,a,{inside[0][2]:1})
        split = b.debtmap['E',12]
        with self.assertRaisesRegex(ValueError,'unrepresentable'):
            debts(b,a,{t[2]:SUB-1 for t in split})
        with self.assertRaisesRegex(ValueError,'irreversible'):
            debts(b,a,{split[-1][2]:1})

    def test_stale_and_noncanonical(self):
        a = coast.initial
        for mask in ([],[[0,0],[0,0]],[[0,True]],[[9,1]],[[1,2],[0,0]]):
            with self.assertRaises(ValueError):
                transition(coast,a,mask)
        with self.assertRaisesRegex(ValueError,'stale'):
            coast(a,'remap',dict(opening='stale',mask=[[0,0]]))


class Window(unittest.TestCase):
    def test_fixed_bed_reference_and_tracer(self):
        # A spatially constant concentration on a moving wet field must stay
        # constant under exact transport. Compare all faces to the E018 oracle.
        g = coast.grid(frozenset({(1,1)}))
        dt = F(1,4000)
        for flat in (True,False):
            bed = tuple(F(0) if flat else F(i%3,64) for i in range(len(g.fine)))
            x = tuple((a*(1+F(i%4,16)),a*F(3,25),a*F(-1,20),
                       a*(1+F(i%4,16))*F(7,13)) for i,a in enumerate(g.model.area))
            ref,log = fv.subcycle_bed(g.mesh,x,dt,2,bed,ratio=2)
            w = HydroWindow(g,dt)
            y,r = w(g.mesh,x,dt,1,bed,ratio=1)
            z,s = w(g.mesh,y,dt,1,bed,ratio=1)
            self.assertEqual((r[0][2],s[0][2]),(log[0][2],log[1][2]))
            self.assertEqual(z,ref)
            self.assertTrue(all(c[3]==F(7,13)*c[0] for c in z))
            self.assertTrue(any(v[0] for v in w.correction.values()))
            self.assertEqual(sum(v[3] for v in z),sum(v[3] for v in x))
            self.assertNotEqual(fv.subcycle_bed(g.mesh,x,dt,2,bed,ratio=1)[0],ref)
            with self.assertRaises(ValueError):
                w(g.mesh,z,dt,1,bed,ratio=1)
            with self.assertRaises(ValueError):
                reflux(g,y,r[0][2],s[0][2][:-1],z)

    def test_atomic_reject_restart_and_tamper(self):
        with TemporaryDirectory() as tmp, Bridge(ROOT).installed():
            path = Path(tmp)/'events.sqlite'
            with closing(Ledger(path,coast.initial,coast)) as l:
                h = token(l.genesis())
                def command(kind,**kw):
                    s = json.loads(l.db.execute('select body from epoch_events order by seq desc limit 1').fetchone()[0])['state']
                    return l.commit(h,kind,dict(opening=pin(s),**kw))
                h = command('remap',mask=[[0,0],[0,1],[1,1]])
                with self.assertRaisesRegex(ValueError,'integral'):
                    command('advance',dt_ns=999999)
                h = command('advance',dt_ns=1000000)
                with self.assertRaisesRegex(ValueError,'lossy'):
                    command('remap',mask=[])
                self.assertEqual(token(l.verify(h)),h)
                h = command('remap',mask=[[1,1]])
                h = command('advance',dt_ns=1000000)
            with closing(Ledger(path,coast.initial,coast)) as l:
                final = l.verify(h)
                self.assertEqual(h[:3],(4,2,2000000))
                self.assertEqual(final['state']['tick'],2000000)
                self.assertEqual(l.db.execute('select count(*) from epoch_events').fetchone(),(5,))
                # Corrupt a disposable test copy only. Recompute the local hash.
                body = json.loads(l.db.execute('select body from epoch_events where seq=2').fetchone()[0])
                body['receipt']['register']['entries'].pop()
                l.db.execute('update epoch_events set hash=?,body=? where seq=2',(pin(body),canonical(body)))
                with self.assertRaisesRegex(ValueError,'replay mismatch'):
                    l.verify(h)


if __name__=='__main__':
    unittest.main(verbosity=2)
