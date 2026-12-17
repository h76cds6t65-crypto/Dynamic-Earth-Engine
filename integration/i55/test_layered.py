"""Pinned actual I46 snapshots; local and persistent receipt checks."""
import copy,hashlib,json,math,sqlite3,sys,tempfile,time,unittest
from pathlib import Path
from contextlib import closing
from fractions import Fraction as F
from layered import LayeredSurface,geometry,layers,mass,local_demands,native
from src.coast_mixed_support import NG,WATER
from src.r02_epoch_ledger import Ledger,pin,token
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import unstock

ROOT=Path(sys.argv.pop(1));PINS={1:'8c8454a8d5c35bb25cb7d99ec09e2f3af885408256ef5f8848abc8a12d775002',2:'ae86e3f6060ed8e2a28a6a742f031ecec0fcbd13734af2d2c4db0f7e8d39de8a'}

def snapshot(f):
    p=ROOT/f'f{f}_carbon.sqlite';assert hashlib.sha256(p.read_bytes()).hexdigest()==PINS[f]
    with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
        h,raw=db.execute('select hash,body from epoch_events order by seq desc limit 1').fetchone();e=json.loads(raw);assert h==pin(e)
    return p,e['state']


def audit(m,old,new,r):
    a,ls=m.validate(old);b,ns=m.validate(new);keys=m.keys;idx={k:i for i,k in enumerate(keys)}
    w=[x[0] for x in a];solid=[x[3] for x in a];bed=[mass(x[0]+x[1]) for x in ls];p=[x[2] for x in ls];carbon=copy.deepcopy(old['carbon']);tx={};outgoing=[F(0)]*len(a)
    for i,v in enumerate(r['rain']):w[i]+=fraction(v)
    for i,j,l,rr in r['faces']:
        q,t=fraction(l[0]),fraction(l[3]);assert q==fraction(rr[0]) and t==fraction(rr[3]);w[i]-=q;solid[i]-=t
        if j is not None:w[j]+=q;solid[j]+=t
    for fi,(i,j,l,rr) in enumerate(r['faces']):
        t=fraction(l[3]);
        if t:
            d,e=(i,j) if t>0 else (j,i);outgoing[d]+=abs(t);tx[f'T:{fi}']=(keys[d],1,keys[e],1,abs(t)*NG)
    for k,v,dem in r['local']:
        i=idx[k];e,d,release,fill,dz=map(fraction,v);de,dd,out=map(fraction,dem);assert e<=de and d<=dd and e<=mass(ls[i][0]) and out==outgoing[i] and d+out<=a[i][3]
        bed[i]+=d-e;solid[i]+=e-d;w[i]+=release-fill;p[i]+=fill-release
        assert dz==geometry(*ns[i][:2],m.datum[i],m.area[i])[0]-geometry(*ls[i][:2],m.datum[i],m.area[i])[0]
        if e:tx['E:'+k]=(k,0,k,1,e*NG)
        if d:tx['D:'+k]=(k,1,k,0,d*NG)
    for name,(k,_),(kk,_),amount in r['dry']:
        assert k==kk;v=fraction(amount);i=idx[k];assert v/NG==solid[i];bed[i]+=v/NG;solid[i]-=v/NG;tx[name]=(k,1,k,0,v)
    # Independently reconstruct actual carbon payments and opening donor spending.
    opening=copy.deepcopy(carbon);gross={}
    for name,q in r['carbon_payments']:
        d,j,e,k,v=tx.pop(name);assert 0<=q<=v
        if not name.startswith('dry:'):gross[d,j]=gross.get((d,j),0)+q;assert gross[d,j]<=opening[d][j]
        else:assert q<=carbon[d][j]
        carbon[d][j]-=q;carbon[e][k]+=q
    assert not tx
    for k,values,tag in r['reset']:
        i=idx[k];sw,pw,ss=map(fraction,values);w[i]+=sw;p[i]+=pw;solid[i]-=ss;assert carbon[k][1]==tag;carbon[k][1]=0
    assert carbon==new['carbon']
    for i,v in enumerate(b):assert (w[i],solid[i],bed[i],p[i])==(v[0],v[3],mass(ns[i][0]+ns[i][1]),ns[i][2])


class Tests(unittest.TestCase):
    def test_native_demands(self):
        for f in (1,2):
            _,s=snapshot(f);m=LayeredSurface(s,frozenset());x,ls=m.validate(m.initial)
            # Mesh order differs from native row-major: use parent identity.
            native_state=s['physical']['coast'];raw=native.worker(native_state,1000000)['result']['rows'];want={(v['i'],v['kind']):v['v'] for v in raw if v['kind'] in 'ED'}
            got=local_demands(x,m.area,ls,m.sea,F(1,1000));mapped={(m.surface.mapping['parents'][m.keys[i]][0],k):float(v) for (i,k),v in got.items()}
            self.assertEqual(set(mapped),set(want));self.assertTrue(all(math.isclose(v,want[k],rel_tol=1e-12,abs_tol=1e-18) for k,v in mapped.items()));print('NATIVE_DEMAND',f,len(want),max(abs(v-want[k]) for k,v in mapped.items()))

    def test_actual(self):
        for f in (1,2):
            p,source=snapshot(f);origin=copy.deepcopy(source);m=LayeredSurface(source,frozenset({(1,1),(2,2)}));s=m.initial;tot=[F(0)]*4;mixed=0;changes=0;max_cfl=0
            with tempfile.TemporaryDirectory() as tmp:
                db=Path(tmp)/'test.db';l=Ledger(db,s,m);h=token(l.genesis())
                for _ in range(2):
                    old=l.verify(h)['state'];q=dict(opening=pin(old),dt_ns=1000000);h=l.commit(h,'advance',q);body=l.verify(h);new=body['state'];r=body['receipt'];audit(m,old,new,r)
                    for _,v,_ in r['local']:
                        for j in range(4):tot[j]+=fraction(v[j])
                        changes+=bool(fraction(v[4]))
                    mixed+=r['mixed'];max_cfl=max(max_cfl,r['cfl']);before=db.read_bytes()
                    for bad in (q,dict(opening=pin(new),dt_ns=1000001)):
                        with self.assertRaises(ValueError):l.commit(h,'advance',bad)
                        self.assertEqual(db.read_bytes(),before)
                self.assertEqual(h[:3],(2,0,2000000));self.assertTrue(all(v>0 for v in tot) and mixed and changes);self.assertEqual(l.db.execute('pragma integrity_check').fetchone(),('ok',));l.close();l=Ledger(db,s,m);self.assertEqual(l.verify(h),body);l.close()
            self.assertEqual(source,origin);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),PINS[f]);print('ACTUAL',f,len(m.keys),mixed,changes,[float(v) for v in tot],max_cfl,h)

    def test_finite_pore_fill(self):
        # Separate synthetic initial condition, never alter I46 snapshot/ledger.
        _,s=snapshot(1);m=LayeredSurface(s,frozenset({(1,1),(2,2)}));g=copy.deepcopy(m.initial);x,ls=m.validate(g)
        from src.r02_joint_checkpoint import wire
        idx=next(i for i,(r,sea) in enumerate(zip(x,m.sea)) if not sea and r[0]>F(1,1000) and ls[i][2]>F(1,1000))
        a,b,p=ls[idx];delta=F(1,1000);ls=list(ls);ls[idx]=(a,b,p-delta);x=list(x);r=x[idx];x[idx]=(r[0]+delta,*r[1:]);g.update(layers=wire(ls),stocks=wire(x));m.validate(g)
        n,r=m(g,'advance',dict(opening=pin(g),dt_ns=1000000));audit(m,g,n,r)
        fill=fraction(r['local'][idx][1][3]);self.assertGreater(fill,F(9,10000));print('FINITE_FILL',float(fill))

    def test_layer_budget(self):
        a=((0,F(2)),(2,F(1)));b=((0,F(3)),);x,y=layers(a,b,F(5,2),F(1),F(3));self.assertEqual((x,y),(((1,F(1)),(2,F(1,2)),(0,F(3,2))),((0,F(3,2)),)))
        with self.assertRaises(ValueError):layers(a,b,F(4),F(0),F(3))
        _,s=snapshot(1);m=LayeredSurface(s,frozenset({(1,1)}));bad=copy.deepcopy(m.initial);bad['carbon'][next(iter(bad['carbon']))][0]+=1
        with self.assertRaises(ValueError):m.validate(bad)
        x,ls=m.validate(m.initial);m.sea=tuple(not v for v in m.sea)
        with self.assertRaisesRegex(ValueError,'dynamic sea topology'):m.check_sea(ls)

if __name__=='__main__':unittest.main(verbosity=2)
