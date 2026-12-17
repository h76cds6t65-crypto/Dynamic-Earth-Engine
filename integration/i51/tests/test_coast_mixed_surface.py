import copy,hashlib,json,sqlite3,sys,tempfile,unittest
from contextlib import closing
from fractions import Fraction as F
from pathlib import Path
from src.coast_mixed_surface import Surface
from src.r02_epoch_ledger import Ledger,pin,token
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import unstock

ROOT=Path(sys.argv.pop(1))
PINS={1:'8c8454a8d5c35bb25cb7d99ec09e2f3af885408256ef5f8848abc8a12d775002',2:'ae86e3f6060ed8e2a28a6a742f031ecec0fcbd13734af2d2c4db0f7e8d39de8a'}

def snapshot(f):
    p=(ROOT/f'f{f}_carbon.sqlite').resolve();assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[f]
    with closing(sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        h,raw=db.execute('select hash,body from epoch_events order by seq desc limit 1').fetchone();e=json.loads(raw);assert h==pin(e)
    return p,e['state']

class Tests(unittest.TestCase):
    def test_actual_surface(self):
        for f in (1,2):
            p,source=snapshot(f);original=copy.deepcopy(source);m=Surface(source,frozenset({(1,1),(2,2)}));g=m.initial;layers=copy.deepcopy(m.layers)
            with tempfile.TemporaryDirectory() as tmp:
                db=Path(tmp)/'candidate.db';l=Ledger(db,g,m);h=token(l.genesis());mix=inner=paid=0;maxcfl=0
                for _ in range(3):
                    old=l.verify(h)['state'];q=dict(opening=pin(old),dt_ns=1000000);h=l.commit(h,'advance',q);e=l.verify(h);r=e['receipt'];s=e['state'];mix+=r['mixed_nonzero'];inner+=r['internal_nonzero'];paid+=sum(v for _,v in r['carbon_payments']);maxcfl=max(maxcfl,r['cfl']);before=db.read_bytes()
                    for invalid in (q,dict(opening=pin(s),dt_ns=1000001)):
                        with self.assertRaises(ValueError):l.commit(h,'advance',invalid)
                        self.assertEqual(db.read_bytes(),before)
                self.assertEqual(h[:3],(3,0,3000000));self.assertTrue(mix and inner and paid);self.assertGreater(fraction(s['rain']),0);self.assertGreater(fraction(s['sea_in'])+fraction(s['sea_out']),0);self.assertGreater(s['carbon_out'],0);self.assertGreater(fraction(s['solid_out']),0);self.assertNotEqual(s['stocks'],g['stocks']);self.assertEqual(m.layers,layers);self.assertEqual(l.db.execute('pragma integrity_check').fetchone(),('ok',));l.close();l=Ledger(db,g,m);self.assertEqual(l.verify(h),e);l.close()
            self.assertEqual(source,original);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),PINS[f]);print('ACTUAL',f,len(m.mesh.keys),mix,inner,paid,s['carbon_out'],maxcfl,h)
    def test_halfstep_screen(self):
        # Supplementary same-support L1 screen (not original M1 convergence).
        # 1% of opening total for surface water, suspended solids and all carbon.
        for f in (1,2):
            _,source=snapshot(f);m=Surface(source,frozenset({(1,1),(2,2)}));a=m.initial;b=m.initial
            for _ in range(3):a,_=m(a,'advance',dict(opening=pin(a),dt_ns=1000000))
            for _ in range(6):b,_=m(b,'advance',dict(opening=pin(b),dt_ns=500000))
            x,y=unstock(a['stocks']),unstock(b['stocks']);err=[sum(abs(r[j]-q[j]) for r,q in zip(x,y,strict=True))/scale for j,scale in ((0,m.water0),(3,m.solid0))]
            err.append(F(sum(abs(v-w) for k in a['carbon'] for v,w in zip(a['carbon'][k],b['carbon'][k])),m.carbon0))
            print('HALFSTEP',f,[float(v) for v in err])
            self.assertTrue(all(v<=F(1,100) for v in err))
    def test_reject(self):
        _,s=snapshot(1);m=Surface(s,frozenset({(1,1)}));g=m.initial;bad=copy.deepcopy(g);bad['carbon'][next(iter(bad['carbon']))][0]+=1
        with self.assertRaises(ValueError):m.validate(bad)
        with self.assertRaises(ValueError):m(g,'remap',{'opening':pin(g)})
        with self.assertRaises(ValueError):m(g,'advance',{'opening':pin(g),'dt_ns':True})

if __name__=='__main__':unittest.main(verbosity=2)
