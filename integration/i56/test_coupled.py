"""Actual archived coast, native demand and adversarial donor checks."""
import copy, hashlib, math, random, tempfile, unittest
from pathlib import Path
from coupled import CoupledSurface, bed_demands, pay, mass, geometry, native, F, NG, pin, fraction
from test_layered import snapshot, PINS
from src.r02_epoch_ledger import Ledger, token


def audit(m,old,new,r):
    x,ls=m.validate(old);y,ns=m.validate(new);keys=m.keys;idx={k:i for i,k in enumerate(keys)}
    water=[v[0] for v in x];pore=[v[2] for v in ls];stock=[[mass(a+b),v[3]] for v,(a,b,p) in zip(x,ls)]
    carbon=copy.deepcopy(old['carbon']);tx={};groups={};b_out=[F(0)]*len(x);b_in=b_out[:];tface={};gross={k:F(0) for k in 'EDBT'};mixed_b=0
    for name,i,j,c,d,v,w in r['solid']:
        v,w=map(fraction,(v,w));assert 0<=w<=v and name not in tx
        groups.setdefault((i,c),[]).append((v,w));gross[name[0]]+=w
        stock[i][c]-=w;stock[j][d]+=w
        if c==0:b_out[i]+=w
        if d==0:b_in[j]+=w
        if w:tx[name]=(i,j,c,d,w*NG)
        if name[0] in 'BT':
            fi=int(name[2:]);a,b=m.surface.mesh.faces[fi][:2];assert (i,j) in ((a,b),(b,a)) and c==d
            if name[0]=='B':
                assert c==0 and not m.sea[i] and not m.sea[j]
                mixed_b+=bool(w) and (('/t' in keys[i])!=('/t' in keys[j]))
            else:tface[fi]=w if a==i else -w
        else:assert i==j and c!=d
    for (i,c),rows in groups.items():
        cap=mass(ls[i][0]) if c==0 else x[i][3];total=sum(v for v,w in rows);scale=min(F(1),cap/total) if total else F(1)
        assert all(w==v*scale for v,w in rows) and sum(w for v,w in rows)<=cap
    for i,v in enumerate(r['rain']):water[i]+=fraction(v)
    for fi,(i,j,l,rr) in enumerate(r['faces']):
        w,t=fraction(l[0]),fraction(l[3]);assert w==fraction(rr[0]) and t==fraction(rr[3])==tface.get(fi,0)
        water[i]-=w
        if j is not None:water[j]+=w
    for k,vals in r['local']:
        i=idx[k];out,inc,release,fill,dz=map(fraction,vals);assert (out,inc)==(b_out[i],b_in[i]);water[i]+=release-fill;pore[i]+=fill-release
        assert dz==geometry(*ns[i][:2],m.datum[i],m.area[i])[0]-geometry(*ls[i][:2],m.datum[i],m.area[i])[0]
    for name,(k,c),(kk,d),v in r['dry']:
        i=idx[k];v=fraction(v);assert k==kk and (c,d)==(1,0) and v/NG==stock[i][1];stock[i][1]-=v/NG;stock[i][0]+=v/NG;tx[name]=(i,i,1,0,v)
    opening=copy.deepcopy(carbon);spent={}
    for name,q in r['carbon_payments']:
        i,j,c,d,v=tx.pop(name);assert 0<=q<=v
        if not name.startswith('dry:'):
            spent[i,c]=spent.get((i,c),0)+q;assert spent[i,c]<=opening[keys[i]][c]
        else:assert q<=carbon[keys[i]][c]
        carbon[keys[i]][c]-=q;carbon[keys[j]][d]+=q
    assert not tx
    for k,vals,tag in r['reset']:
        i=idx[k];sw,pw,ss=map(fraction,vals);water[i]+=sw;pore[i]+=pw;stock[i][1]-=ss;assert carbon[k][1]==tag;carbon[k][1]=0
    assert carbon==new['carbon']
    for i,v in enumerate(y):assert (water[i],pore[i],*stock[i])==(v[0],ns[i][2],mass(ns[i][0]+ns[i][1]),v[3])
    return gross,mixed_b


class Tests(unittest.TestCase):
    def test_native_b(self):
        for f in (1,2):
            _,s=snapshot(f);m=CoupledSurface(s,frozenset());x,ls=m.validate(m.initial)
            p=m.surface.mapping['parents'];want={(v['i'],v['j']):v['v'] for v in native.worker(s['physical']['coast'],1000000)['result']['rows'] if v['kind']=='B' and v['v']}
            got={(p[m.keys[i]][0],p[m.keys[j]][0]):float(v) for i,j,v in bed_demands(x,m.area,ls,m.sea,F(1,1000),m.surface.mesh).values() if v}
            self.assertEqual(set(got),set(want));self.assertTrue(all(math.isclose(v,want[k],rel_tol=1e-12,abs_tol=1e-18) for k,v in got.items()));print('NATIVE_B',f,len(want),max(abs(v-want[k]) for k,v in got.items()))

    def test_opening_caps(self):
        rng=random.Random(56)
        for _ in range(3000):
            a,b=F(rng.randrange(0,50),7),F(rng.randrange(0,50),11);opening={0:(a,b),1:(F(0),F(0))}
            rows=[('E',0,0,0,1,F(rng.randrange(1,100),13)),('B',0,1,0,0,F(rng.randrange(1,100),17)),('D',0,0,1,0,F(rng.randrange(1,100),19)),('T',0,1,1,1,F(rng.randrange(1,100),23)),('return',1,0,0,0,F(10))]
            paid=pay(opening,rows);self.assertEqual(paid,pay(opening,list(reversed(rows))))
            by={r[0]:r[-1] for r in paid};self.assertEqual(by['return'],0)
            for c,names,cap in [(0,('E','B'),a),(1,('D','T'),b)]:
                demand=sum(r[-1] for r in rows if r[0] in names);self.assertEqual(sum(by[n] for n in names),min(cap,demand))
        with self.assertRaises(ValueError):pay(opening,rows+rows[:1])
        print('CAPS',3000)

    def test_actual(self):
        for f in (1,2):
            p,source=snapshot(f);origin=copy.deepcopy(source);m=CoupledSurface(source,frozenset({(1,1),(2,2)}));s=m.initial;tot={k:F(0) for k in 'EDBT'};mixed=mixed_b=0
            with tempfile.TemporaryDirectory() as tmp:
                db=Path(tmp)/'test.db';l=Ledger(db,s,m);h=token(l.genesis())
                for _ in range(2):
                    old=l.verify(h)['state'];q=dict(opening=pin(old),dt_ns=1000000);h=l.commit(h,'advance',q);body=l.verify(h);new=body['state'];r=body['receipt'];gross,mb=audit(m,old,new,r)
                    for k,v in gross.items():tot[k]+=v
                    mixed+=r['mixed'];mixed_b+=mb;before=db.read_bytes()
                    for bad in (q,dict(opening=pin(new),dt_ns=1000001)):
                        with self.assertRaises(ValueError):l.commit(h,'advance',bad)
                        self.assertEqual(db.read_bytes(),before)
                self.assertEqual(h[:3],(2,0,2000000));self.assertTrue(all(v>0 for v in tot.values()) and mixed and mixed_b);self.assertEqual(l.db.execute('pragma integrity_check').fetchone(),('ok',));l.close();l=Ledger(db,s,m);self.assertEqual(l.verify(h),body);l.close()
            self.assertEqual(source,origin);self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),PINS[f]);print('ACTUAL',f,len(m.keys),mixed,mixed_b,{k:float(v) for k,v in tot.items()},h)

if __name__=='__main__':unittest.main(verbosity=2)
