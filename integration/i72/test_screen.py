"""Admission guardrails and cold-origin replay controls."""
from copy import deepcopy
import os
from pathlib import Path
from unittest import TestCase, main

from coast_screen import compare, protocol
from spatial_carbon import fresh, groups, project
from trace_carbon import transport, F, NG
from run_common import load_audit
from resume import environment

ROOT = Path(os.environ['M1_ROOT']).resolve()


def screen(values, mutate=lambda r,p:None):
    rows = {f:dict(factor=f,cells=25*f*f,area_m2='25',protocol='native-sea-5000-0',
                   native_start_ns=0,tick_ns=10**9,head=[1000,0,10**9,'test'],
                   reset_audits=1000,db_sha256='test',export_ng=str(v),carbon_export_ng=0)
            for f,v in zip((1,2,4),values,strict=True)}
    proof = {f:dict(r,receipt_audits=1000,receipt_inventory_residual_exact=0,
                    max_cfl=.4,dt_counts={'1000000':1000}) for f,r in rows.items()}
    mutate(rows,proof)
    return compare(ROOT,rows,proof)


class Screen(TestCase):
    def test_threshold_and_strict_contraction(self):
        self.assertTrue(screen((50,90,100))['gate_pass'])
        self.assertFalse(screen((80,90,100))['gate_pass'])
        self.assertFalse(screen((50,89,100))['gate_pass'])
        self.assertFalse(screen((0,0,0))['gate_pass'])

    def test_require_matching_replays(self):
        for mutate in [lambda r,p:p.pop(2), lambda r,p:r[2].update(tick_ns=999999999),
                       lambda r,p:p[4].update(receipt_audits=999),
                       lambda r,p:p[1].update(receipt_inventory_residual_exact=1),
                       lambda r,p:r[1].update(area_m2='24'), lambda r,p:p[4].update(max_cfl=.401),
                       lambda r,p:p[4].update(db_sha256='wrong'),
                       lambda r,p:r[4].update(carbon_export_ng=2)]:
            with self.assertRaises(ValueError):
                screen((50,90,100),mutate)

    def test_protocol(self):
        events = [dict(kind='genesis',tick=0)] + [
            dict(kind='sea_level',request=dict(level_mm=mm),tick=0) for mm in (5000,0)]
        self.assertEqual(protocol(events),'native-sea-5000-0')
        with self.assertRaises(ValueError):
            protocol(events[:1]+events[:0:-1])


class Carbon(TestCase):
    @classmethod
    def setUpClass(cls):
        environment()
        cls.origins = [fresh(ROOT,f) for f in (1,2,4)]

    def test_geographic_groups(self):
        from src import m1_coast_durable as d
        base = d.genesis(1)
        tags = project(base,base)
        for f in (1,2,4):
            g = d.genesis(f)
            fix = project(g,base)
            bins = groups(f,g['coast']['cells'])
            self.assertEqual([[sum(fix[i][0] for i in ids),0] for ids in bins],tags)
        g['coast']['cells'].reverse()
        with self.assertRaises(ValueError):
            project(g,base)

    def test_cold_solver(self):
        from src.r02_epoch_ledger import canonical, pin
        from layered import mass
        audit,_ = load_audit(ROOT/'I62/overlay/test_bounded.py')
        for m,c,_ in self.origins:
            a,b = m.initial,c.initial
            rows,layers = m.validate(a)
            inv = {k:(mass(u+v)*NG,r[3]*NG) for k,r,(u,v,_) in zip(m.keys,rows,layers)}
            old,new = deepcopy(a['carbon']),deepcopy(b['carbon'])
            for _ in range(2):
                x,r = m(a,'advance',dict(opening=pin(a),dt_ns=10**6))
                y,t = c(b,'advance',dict(opening=pin(b),dt_ns=10**6))
                audit(c,b,y,t)
                inv,old,new,s0,s1 = transport(m.keys,inv,old,new,r)
                assert old == x['carbon'] and new == y['carbon']
                assert x['carbon_out']-a['carbon_out'] == s0 and y['carbon_out']-b['carbon_out'] == s1
                remove_tags = lambda v: canonical({k:w for k,w in v.items()
                                                  if k not in ('carbon','context','carbon_out')})
                assert remove_tags(x) == remove_tags(y)
                bad = dict(r,carbon_payments=r['carbon_payments']+[['unknown',1]])
                with self.assertRaises(ValueError):
                    transport(m.keys,inv,old,new,bad)
                a,b = x,y


if __name__ == '__main__':
    main()
