import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import scenario_pack as sp,m0_v19 as rt,local_play as lp
from src.m0 import Rejected,canonical,digest
from tools.play_tutorial import run
BASE=Path('content/river_valley_tutorial.json').read_bytes()
NATURAL=Path('content/natural_observation.json').read_bytes()

def load_data(d):return sp.load(json.dumps(d).encode())
def play(t):
    out=[]
    while (s:=t.current()) is not None:
        if s['kind']=='action':
            assert t.preview()['status']=='READY';r=t.confirm()
        else:r=t.next()
        out.append(r)
        if r.get('status') in ('UNAVAILABLE','BLOCKED','PARTIAL','GOAL_UNMET'):break
    return out
class ScenarioTests(unittest.TestCase):
    def test_full_tutorial(self):
        with sp.Tutorial(sp.load(BASE)) as t:
            r=play(t);s=t.world.verify();self.assertEqual(t.index,10);self.assertEqual(s['version'],7);self.assertEqual(s['tick'],750000000);self.assertEqual(s['trade']['tokens'],{'A':23,'B':17});self.assertEqual(r[-1],{'status':'GOAL_MET'});self.assertEqual(s['land']['projects']['lesson-farm']['status'],'COMPLETE');self.assertEqual(s['trade']['contracts']['lesson-trade']['status'],'DELIVERED')
    def test_natural(self):
        with sp.Tutorial(sp.load(NATURAL)) as t:
            r=play(t);s=t.world.verify();self.assertEqual(t.index,3);self.assertEqual(s['tick'],250000000);self.assertEqual(s['delegations'],{});self.assertEqual(r[-1]['cells'],[])
    def test_import_no_world(self):
        with patch.object(rt,'World',side_effect=AssertionError):sp.load(BASE)
    def test_explicit_confirmation(self):
        with sp.Tutorial(sp.load(BASE)) as t:
            t.next();s=t.world.snapshot()
            for f in (t.next,t.confirm):
                with self.assertRaises(Rejected):f()
            self.assertEqual(t.preview(),{'status':'READY'});self.assertEqual(t.world.snapshot(),s);self.assertEqual(t.confirm()['status'],'ACTIVE');self.assertEqual(t.index,2)
            with self.assertRaises(Rejected):t.confirm()
            self.assertEqual(t.world.verify()['version'],1)
    def test_isolation_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'main.db';w=rt.World(p);w.checkpoint();w.close();original=p.read_bytes()
            with sp.Tutorial(sp.load(BASE)) as a,sp.Tutorial(sp.load(BASE)) as b:
                path=Path(a._tmp.name);self.assertNotEqual(a._tmp.name,b._tmp.name);play(a);self.assertEqual(b.world.verify(),rt.genesis());self.assertEqual(p.read_bytes(),original)
            self.assertFalse(path.exists());self.assertEqual(p.read_bytes(),original)
    def test_bad_bytes(self):
        for raw in (b'',b'\xff',b'{}',b'['*1000,b' '*32769,b'{"schema":1,"schema":1}',BASE.replace(b'"price":3',b'"price":NaN'),BASE.replace(b'"price":3',b'"price":true'),BASE.replace(b'Two villages',b'\\ud800')):
            with self.subTest(raw=raw[:60]),self.assertRaises(Rejected):sp.load(raw)
    def test_unknown_fields(self):
        for k,v in [('path','/tmp/live.db'),('script','import os'),('url','https://example.org'),('state',{})]:
            d=json.loads(BASE);d[k]=v
            with self.assertRaises(Rejected):load_data(d)
    def test_allowlist(self):
        for op in ('step','sea_level','rotate','delegate','host select','__import__'):
            d=json.loads(BASE);d['steps'][1]['op']=op
            with self.assertRaises(Rejected):load_data(d)
    def test_limits_and_type(self):
        for field,value in [('delta_ns',0),('delta_ns',250000001),('delta_ns',True),('delta_ns',-1)]:
            d=json.loads(BASE);d['steps'][2][field]=value
            with self.assertRaises(Rejected):load_data(d)
        d=json.loads(BASE);d['steps']*=4
        with self.assertRaises(Rejected):load_data(d)
        d=json.loads(BASE);d['steps'][4]['key']='farm'
        with self.assertRaises(Rejected):load_data(d)
    def test_natural_rejects_person(self):
        d=json.loads(BASE);d['profile']='natural'
        with self.assertRaises(Rejected):load_data(d)
    def test_unavailable_action_does_not_advance(self):
        d=json.loads(BASE);d['steps'][1]['args']['plot']='r3c3'
        with sp.Tutorial(load_data(d)) as t:
            t.next();s=t.world.snapshot();self.assertEqual(t.preview(),lp.deny());self.assertEqual(t.index,1);self.assertEqual(t.world.verify(),s)
    def test_goal_privacy(self):
        d=json.loads(BASE);d['steps'][3]['person']='bob'
        with sp.Tutorial(load_data(d)) as t:
            r=play(t);self.assertEqual(r[-1],{'status':'GOAL_UNMET'});self.assertEqual(t.index,3);self.assertEqual(t.world.verify()['version'],2)
    def test_goal_and_observe_read_only(self):
        with sp.Tutorial(sp.load(BASE)) as t:
            s=t.world.snapshot();t.next();self.assertEqual(s,t.world.snapshot());t.preview();t.confirm();t.next();s=t.world.snapshot();t.next();self.assertEqual(s,t.world.snapshot())
    def test_immutable_pack_and_current(self):
        p=sp.load(BASE);old=p.checksum;p.data()['steps'].clear();self.assertEqual(p.checksum,old)
        with sp.Tutorial(p) as t:
            t.current()['person']='bob';self.assertEqual(t.current()['person'],'alice')
    def test_clock_partial_no_retry(self):
        with sp.Tutorial(sp.load(NATURAL)) as t:
            t.next()
            with patch.object(t.host,'advance',return_value={'status':'PARTIAL','tick_ns':123}):self.assertEqual(t.next()['status'],'PARTIAL')
            with self.assertRaises(Rejected):t.next()
            self.assertEqual(t.index,1)
    def test_cli(self):
        output=io.StringIO();self.assertEqual(run(sp.load(BASE),io.StringIO('next\npreview\nconfirm\nnext\nnext\npreview\nconfirm\npreview\nconfirm\npreview\nconfirm\nnext\nnext\nnext\n'),output),'COMPLETE');self.assertIn('DELIVERED',output.getvalue())
        self.assertEqual(run(sp.load(BASE),io.StringIO('next\npreview\nquit\n'),io.StringIO()),'STOPPED')
    def test_canonical_digest(self):
        p=sp.load(BASE);q=load_data(json.loads(BASE));self.assertEqual(p.checksum,q.checksum);self.assertEqual(p.data(),q.data())
        with self.assertRaises(Rejected):sp.Pack('{}')
