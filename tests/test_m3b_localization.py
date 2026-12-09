import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import localization as loc,scenario_pack as sp,m0_v19 as rt
from src.m0 import Rejected
from tools.play_localized import local,tutorial

RAW=Path('locales/zh-Hant.json').read_bytes()
BASE=sp.load(Path('content/river_valley_tutorial.json').read_bytes())
NAT=sp.load(Path('content/natural_observation.json').read_bytes())
CMDS='next\npreview\nconfirm\nnext\nnext\npreview\nconfirm\npreview\nconfirm\npreview\nconfirm\nnext\nnext\nnext\n'
def raw(d):return json.dumps(d,ensure_ascii=False).encode()
def zh():d=loc.Display();d.activate('zh-Hant',RAW);return d

def run_t(p,d,cmd):
    out=io.StringIO();result=tutorial(p,io.StringIO(cmd),out,d);return result,[json.loads(x) for x in out.getvalue().splitlines()]
class LocalizationTests(unittest.TestCase):
    def test_coverage(self):self.assertEqual(set(loc.LocalePack(RAW).entries()),set(loc.BASE));self.assertEqual(zh().message('status.DELIVERED')['text'],'已交付')
    def test_typed_placeholders(self):
        d=zh();self.assertEqual(d.message('ui.step',step=2,count=10)['text'],'第 2 步，共 10 步')
        for a in ({'step':True,'count':10},{'step':'2','count':10},{'step':2},{'step':0,'count':10},{'step':2,'count':33}):
            with self.assertRaises(Rejected):d.message('ui.step',**a)
    def test_invalid_templates(self):
        for s in ('{step.__class__} {count}','{step[0]} {count}','{step!r} {count}','{step} {step} {count}','{step}','{step} {count}\x1b','{step} {count}\u202e','{step} {count}\n'):
            p=json.loads(RAW);p['entries']['ui.step']=s
            with self.assertRaises(Rejected):loc.LocalePack(raw(p))
    def test_invalid_data(self):
        for b in (b'',b'\xff',b'{}',b' '*32769,b'['*1000,RAW.replace(b'"schema": 1',b'"schema": 1, "schema": 1'),RAW.replace(b'"schema": 1',b'"schema": true'),RAW.replace(b'"schema": 1',b'"schema": NaN')):
            with self.assertRaises(Rejected):loc.LocalePack(b)
    def test_unknown_fields_keys_stale(self):
        for field,value in [('script','x'),('source_hash','bad'),('locale','zh-Hans'),('license','unknown')]:
            p=json.loads(RAW);p[field]=value
            with self.assertRaises(Rejected):loc.LocalePack(raw(p))
        p=json.loads(RAW);p['entries']['hidden.secret']='hidden'
        with self.assertRaises(Rejected):loc.LocalePack(raw(p))
    def test_fallback(self):
        p=json.loads(RAW);del p['entries']['status.DELIVERED'];d=zh();d.activate('zh-Hant',raw(p));self.assertEqual(d.message('status.DELIVERED'),{'key':'status.DELIVERED','text':'Delivered','source':'fallback-en'});self.assertEqual(d.message('missing.key')['source'],'unknown-key')
    def test_atomic_activation(self):
        d=zh();before=d.message('ui.welcome')
        for tag,b in [('zh-Hant',b'{}'),('zh-Hans',RAW)]:
            with self.assertRaises(Rejected):d.activate(tag,b)
            self.assertEqual(d.message('ui.welcome'),before)
        d.activate('en');self.assertEqual(d.message('ui.welcome')['source'],'en')
    def test_immutable(self):
        p=loc.LocalePack(RAW)
        with self.assertRaises(TypeError):p.entries()['ui.welcome']='x'
    def test_revision_binding(self):
        d=zh();meta=BASE.data();self.assertEqual(d.content(meta['id'],BASE.checksum,meta['title'])['source'],'zh-Hant');meta['steps'][1]['args']['plot']='r3c4';p=sp.load(raw(meta));self.assertEqual(d.content(meta['id'],p.checksum,meta['title'])['source'],'original');self.assertEqual(d.content(meta['id'],BASE.checksum,'different')['source'],'original')
    def test_no_world_dependency(self):
        with patch.object(rt,'World',side_effect=AssertionError):self.assertEqual(zh().present({'status':'READY'})['message']['text'],'待確認')
    def test_civil_equivalence(self):
        a,x=run_t(BASE,loc.Display(),CMDS);b,y=run_t(BASE,zh(),CMDS)
        self.assertEqual((a,b),('COMPLETE','COMPLETE'));self.assertEqual([i['data'] for i in x if 'data'in i],[i['data'] for i in y if 'data'in i]);self.assertNotEqual(x,y)
    def test_natural_equivalence(self):
        a,x=run_t(NAT,loc.Display(),'next\n'*3);b,y=run_t(NAT,zh(),'next\n'*3);self.assertEqual((a,b),('COMPLETE','COMPLETE'));self.assertEqual([i['data'] for i in x if 'data'in i],[i['data'] for i in y if 'data'in i])
    def test_switch_pending_tutorial(self):
        a,x=run_t(BASE,loc.Display(),CMDS);b,y=run_t(BASE,loc.Display(),CMDS.replace('preview\nconfirm','preview\nlocale zh-Hant\nconfirm',1));self.assertEqual(a,b);self.assertEqual([i['data'] for i in x if 'data'in i],[i['data'] for i in y if 'data'in i]);self.assertTrue(any(i['message']['source']=='zh-Hant' for i in y))
    def test_local_state_and_journal(self):
        cmd='host select alice\n\nhost grant\npreview p build {"project_id":"p","plot":"r3c2","kind":"farm"}\nconfirm p\nhost advance 250000000\nlook\nreceipt p\nquit\n';records=[]
        with tempfile.TemporaryDirectory() as tmp:
            for i,d in enumerate((loc.Display(),zh())):
                w=rt.World(Path(tmp)/f'{i}.db');out=io.StringIO();local(w,io.StringIO(cmd if i==0 else cmd.replace('confirm p','locale en\nconfirm p\nlocale zh-Hant')),out,d);records.append((w.verify(),w.db.execute('SELECT * FROM journal19 ORDER BY version').fetchall(),[r['data'] for r in map(json.loads,out.getvalue().splitlines()) if 'data' in r]));w.close()
        self.assertEqual(records[0],records[1])
    def test_private_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=rt.World(Path(tmp)/'w.db');out=io.StringIO();before=w.snapshot();local(w,io.StringIO('host select alice\nlocale zh-Hant\nlook\nmode observer\nlook\nquit\n'),out,loc.Display());self.assertEqual(w.verify(),before);rows=[r['data'] for r in map(json.loads,out.getvalue().splitlines()) if 'data'in r];self.assertIsNone(rows[-1]['person']);self.assertEqual(rows[-1]['cells'],[]);self.assertEqual(rows[-1]['contracts'],{});self.assertNotIn('version',rows[-1]);w.close()
    def test_failed_switch_retains_language(self):
        a,x=run_t(NAT,zh(),'locale zh-Hans\nnext\nnext\nnext\n');self.assertEqual(a,'COMPLETE');self.assertTrue(any(i['message']['key']=='ui.locale_invalid' and i['message']['source']=='zh-Hant' for i in x))
if __name__=='__main__':unittest.main()
