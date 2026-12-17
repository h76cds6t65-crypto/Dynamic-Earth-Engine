"""Friction stage and full mixed-coast persistent tests."""
import copy,hashlib,math,random,tempfile,unittest
from pathlib import Path
from fractions import Fraction as F
from friction import friction,kinetic
from coast_friction import FrictionSurface
from test_layered import snapshot,PINS
from test_coupled import audit
from src.r02_epoch_ledger import Ledger,pin,token
from src.r02_epoch_physics import fraction


def momentum_audit(m,old,new,r):
    x,_=m.validate(old); y,_=m.validate(new)
    pre=[list(v[:3]) for v in x]
    for a,w in zip(pre,r['rain'],strict=True):a[0]+=fraction(w)
    for i,j,l,rr in r['faces']:
        for k in (0,1,2):
            pre[i][k]-=fraction(l[k])
            if j is not None:pre[j][k]+=fraction(rr[k])
    after=[];diss=F(0);nonzero=0
    for (v,qx,qy),(f,delta,loss) in zip(pre,r['friction'],strict=True):
        f=fraction(f);dq=tuple(map(fraction,delta));loss=fraction(loss);q=(qx,qy);z=tuple(a*f for a in q)
        assert 0<=f<=1 and dq==tuple(b-a for a,b in zip(q,z)) and loss==kinetic(v,q)-kinetic(v,z)>=0
        after.append([v,*z]);diss+=loss;nonzero+=loss>0
    for a,(_,vs) in zip(after,r['local'],strict=True):
        _,_,release,fill,_=map(fraction,vs);v=a[0]+release
        a[1:]=[q*(1-fill/v) if v else F(0) for q in a[1:]];a[0]=v-fill
    idx={k:i for i,k in enumerate(m.keys)}
    for k,_,_ in r['reset']:after[idx[k]][1:]=[F(0),F(0)]
    assert all(tuple(a[1:])==v[1:3] for a,v in zip(after,y,strict=True))
    for j in (1,2):assert sum(v[j] for v in y)-sum(v[j] for v in x)==sum(fraction(a[j-1]) for a in r['impulse'])
    return diss,nonzero


class Tests(unittest.TestCase):
    def test_factor(self):
        rng=random.Random(57); rows=[(F(0),F(0),F(0),F(0)),(F(1),F(0),F(0),F(1))];areas=[F(1),F(1)]
        for _ in range(1000):
            rows.append((F(rng.randrange(1,10000),10000),F(rng.randrange(-100,101),100),F(rng.randrange(-100,101),100),F(1)))
            areas.append(F(rng.choice([1,4,16]),16))
        dt=F(1,1000);out,receipts=friction(rows,areas,dt);mx=0
        for r,a,o,(f,dq,loss) in zip(rows,areas,out,receipts,strict=True):
            v,qx,qy,s=r;want=1/(1+float(dt)*9.81*.025**2*math.hypot(float(qx/a),float(qy/a))/(float(v)/float(a))**(7/3)) if v else 0
            mx=max(mx,abs(float(f)-want));self.assertTrue(math.isclose(float(f),want,rel_tol=1e-14,abs_tol=1e-16));self.assertEqual(o,(v,qx*f,qy*f,s));self.assertEqual(dq,(o[1]-qx,o[2]-qy));self.assertGreaterEqual(loss,0)
            self.assertEqual(loss,kinetic(v,(qx,qy))-kinetic(v,o[1:3]))
        self.assertEqual(out[0],rows[0]);self.assertEqual(out[1],rows[1]);self.assertTrue(any(x[2]>0 for x in receipts));print('FACTORS',len(rows),mx)
        with self.assertRaises(ValueError):friction([(F(0),F(1),F(0),F(0))],[F(1)],dt)
        with self.assertRaises(ValueError):friction(rows,areas,F(0))

    def test_actual(self):
        for f in (1,2):
            p,source=snapshot(f);original=copy.deepcopy(source);m=FrictionSurface(source,frozenset({(1,1),(2,2)}));s=m.initial
            total=F(0);count=mixed=mb=0
            with tempfile.TemporaryDirectory() as tmp:
                db=Path(tmp)/'candidate.db';l=Ledger(db,s,m);h=token(l.genesis())
                for _ in range(2):
                    old=l.verify(h)['state'];q=dict(opening=pin(old),dt_ns=1000000);h=l.commit(h,'advance',q);body=l.verify(h);new=body['state'];r=body['receipt'];gross,b=audit(m,old,new,r);d,n=momentum_audit(m,old,new,r)
                    total+=d;count+=n;mixed+=r['mixed'];mb+=b;self.assertTrue(all(v>0 for v in gross.values()));before=db.read_bytes()
                    for bad in (q,dict(opening=pin(new),dt_ns=1000001)):
                        with self.assertRaises(ValueError):l.commit(h,'advance',bad)
                        self.assertEqual(db.read_bytes(),before)
                self.assertEqual(h[:3],(2,0,2000000));self.assertTrue(total>0 and count and mixed and mb);self.assertEqual(l.db.execute('pragma integrity_check').fetchone(),('ok',));l.close();l=Ledger(db,s,m);self.assertEqual(l.verify(h),body);l.close()
            self.assertEqual(source,original);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),PINS[f]);print('ACTUAL',f,len(m.keys),mixed,mb,count,float(total),h)

if __name__=='__main__':unittest.main(verbosity=2)
