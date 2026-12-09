import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import cycle_envelope as e, road_villages as v, road_natural as hyd, road_land as land, road_logistics as trade, m0_v19 as r, m0_v18 as old, core_recovery_audit as audit, demography as demo
from src.m0 import Rejected
C=v.CYCLE

def ready(s=None):
    s=r.genesis() if s is None else s
    end=s['civil']['next_tick'];hyd.step(s['natural'],s['tick'],end,paved=land.paved(s['land']),owned_coast=True,owned_step=True)
    trade.settle_due(s,end,owned_grain=True)
    return (s['civil'],s['natural'],end,s['trade'],s['land'])

def apply(s,actor,op,**a):return r.apply(actor,r.command(str(s['version']),s['version'],op,**a),s)[0]

class CycleEnvelope(unittest.TestCase):
    def test_parity(self):
        a=ready();b=copy.deepcopy(a);self.assertEqual(e.publish(*a),v.cycle(*b,owned=True,owned_land=True));self.assertEqual(a,b)
    def test_reference_modes(self):
        a=ready();b=copy.deepcopy(a);self.assertEqual(e.publish(*a,full=False),e.publish(*b,full=True));self.assertEqual(a,b)
    def test_deadline(self):
        a=ready();before=copy.deepcopy(a)
        for bad in (True,C-1,C+1):
            with self.assertRaises(Rejected):e.publish(a[0],a[1],bad,a[3],a[4])
        self.assertEqual(a,before)
    def test_faults(self):
        real=v.cycle
        for mode in ('population','grain','health','demography','clock','water','trade','land','receipt','raise'):
            a=ready();before=copy.deepcopy(a)
            def fault(c,n,tick,t,l,**kw):
                rec=real(c,n,tick,t,l,**kw)
                if mode=='population':c['villages']['A']['population']+=1
                elif mode=='grain':c['villages']['A']['grain_g']+=1
                elif mode=='health':c['villages']['B']['health']['named_level']=0
                elif mode=='demography':c['villages']['A']['demography']['births']+=1
                elif mode=='clock':c['next_tick']+=C
                elif mode=='water':n['water_ng']['r2c3']+=1
                elif mode=='trade':t['tokens']['A']+=1
                elif mode=='land':l['parcels']['r3c2'][0]='B'
                elif mode=='receipt':rec['water_sink_ng']+=1
                else:raise Rejected('injected')
                return rec
            with self.subTest(mode=mode),patch.object(v,'cycle',side_effect=fault),self.assertRaises(Rejected):e.publish(*a)
            self.assertEqual(a,before)
    def test_cohorts(self):
        s=apply(r.genesis(),'coordinator','birth',village='A',count=2)
        a=ready(s);before=copy.deepcopy(a[0]);rec=e.publish(*a)
        for k,row in before['villages'].items():
            h,d,f=demo.reference_feed(row,rec['villages'][k]['consumed_g'],before['cycles']);new=a[0]['villages'][k]
            self.assertEqual((new['health'],new['dependents'],rec['villages'][k]['named_fed']),(h,d,f))
    def test_flood(self):
        s=apply(r.genesis(),'coordinator','sea_level',level_mm=5000);a=ready(s);rec=e.publish(*a);self.assertTrue(rec['intake_flooded']);self.assertEqual(rec['water_sink_ng'],0)
    def test_legacy_route(self):
        with patch.object(e,'publish',side_effect=AssertionError('legacy route')):old.apply('coordinator',old.command('s',0,'step',to=C),old.genesis())
    def test_active_boundary(self):
        with patch.object(e,'publish',wraps=e.publish) as spy:
            s=apply(r.genesis(),'coordinator','step',to=C//2);self.assertEqual(spy.call_count,0)
            s=apply(s,'coordinator','step',to=C);self.assertEqual(spy.call_count,1);self.assertEqual(s['civil']['cycles'],1)
    def test_persistent_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'w.db';w=r.World(path)
            try:
                p=r.command('step',0,'step',to=C);before=audit.snapshot(w)
                with patch.object(v,'cycle',side_effect=Rejected('injected')),self.assertRaises(Rejected):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before);rec=w.execute('coordinator',p,1);self.assertEqual(w.execute('coordinator',p,1),rec);w.checkpoint();fp=audit.fingerprints(w)
            finally:w.close()
            w=r.World(path)
            try:self.assertEqual(audit.fingerprints(w),fp)
            finally:w.close()
    def test_nested_registry(self):
        import csv
        p=Path(__file__).resolve().parents[1]/'docs/m0r18_registry.csv'
        with p.open() as f:rows=list(csv.DictReader(f))
        paths=[row['path'] for row in rows];self.assertEqual(len(paths),62);self.assertEqual(len(set(paths)),62)
        nested={p.removeprefix('civil/villages/*/') for p in paths[45:]}
        for row in r.genesis()['civil']['villages'].values():
            expected={'health/named_level'}|{f'health/anonymous/{i}' for i in range(len(row['health']['anonymous']))}|{f'dependents/{i}' for i in range(len(row['dependents']))}|{'demography/'+k for k in row['demography']}
            self.assertEqual(nested,expected)
        self.assertTrue(all(row['coverage']=='bounded nested candidate' for row in rows[45:]))
