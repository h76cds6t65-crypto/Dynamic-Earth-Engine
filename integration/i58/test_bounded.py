"""Independent receipt reconstruction and paired exact-reference window."""
import copy,random,tempfile,unittest,time,json,sys
from pathlib import Path
from collections import defaultdict
from bounded import BoundedSurface, bounded_pay, debt_key, SUB, MOM, F, NG, pin, fraction, mass, geometry
from coast_friction import FrictionSurface
from friction import kinetic
from test_layered import snapshot
from src.r02_epoch_ledger import Ledger,token,canonical


def audit(m,old,new,r):
    x,ls=m.validate(old);y,ns=m.validate(new);keys=m.keys;idx={k:i for i,k in enumerate(keys)}
    water=[v[0] for v in x];pore=[v[2] for v in ls];stock=[[mass(a+b),v[3]] for v,(a,b,p) in zip(x,ls)]
    q=[list(v[1:3]) for v in x]; carbon=copy.deepcopy(old['carbon']);tx={};groups=defaultdict(list); tface={};gross={k:F(0) for k in 'EDBT'};b_out=[F(0)]*len(x);b_in=b_out[:];fb={a[0]:a[1:] for a in r['feedback']};assert len(fb)==len(r['feedback']); closing={}; err=F(0);cancel=0
    for name,i,j,c,d,v,w in r['solid']:
        v,w=map(fraction,(v,w));assert w>=0 and (w*NG).denominator==1
        k=debt_key((name,i,j,c,d));a,o,p,n,z,mode=fb.pop(k);assert o==old['debts'].get(k,0) and w*NG==p and a+o==p*SUB+n+z and 0<=n<SUB and z>=0
        if n:closing[k]=n
        groups[i,c].append((v,w,a));gross[name[0]]+=w;cancel+=z
        stock[i][c]-=w;stock[j][d]+=w
        if c==0:b_out[i]+=w
        if d==0:b_in[j]+=w
        if w:tx[name]=(i,j,c,d,w*NG)
        if name[0] in 'BT':
            fi=int(name[2:]);a,b=m.surface.mesh.faces[fi][:2];assert (i,j) in ((a,b),(b,a)) and c==d
            if name[0]=='T':tface[fi]=w if a==i else -w
        else:assert i==j and c!=d
    for (i,c),rows in groups.items():
        cap=mass(ls[i][0]) if c==0 else x[i][3];total=sum(v for v,w,a in rows);scale=min(F(1),cap/total) if total else F(1)
        assert sum(w for v,w,a in rows)<=cap
        for v,w,a in rows:
            ideal=v*scale;assert a==int(ideal*NG*SUB) and abs(w-ideal)<F(1,NG);err+=ideal*NG*SUB-a
    for k,(a,o,p,n,z,mode) in fb.items():assert (a,p,n,mode)==(0,0,0,'inactive') and o==z==old['debts'][k];cancel+=z
    assert closing==new['debts']
    for i,v in enumerate(r['rain']):water[i]+=fraction(v)
    for fi,(i,j,l,rr) in enumerate(r['faces']):
        w,t=fraction(l[0]),fraction(l[3]);assert w==fraction(rr[0]) and t==fraction(rr[3])==tface.get(fi,0);water[i]-=w
        for k in (0,1):q[i][k]-=fraction(l[k+1])
        if j is not None:
            water[j]+=w
            for k in (0,1):q[j][k]+=fraction(rr[k+1])
    for i,(factor,delta,loss) in enumerate(r['friction']):
        f=fraction(factor);after=[v*f for v in q[i]];assert tuple(map(fraction,delta))==tuple(b-a for a,b in zip(q[i],after)) and fraction(loss)==kinetic(water[i],q[i])-kinetic(water[i],after)>=0;q[i]=after
    for k,vals in r['local']:
        i=idx[k];out,inc,release,fill,dz=map(fraction,vals);assert (out,inc)==(b_out[i],b_in[i]);v=water[i]+release;q[i]=[a*(1-fill/v) if v else F(0) for a in q[i]];water[i]=v-fill;pore[i]+=fill-release
        assert dz==geometry(*ns[i][:2],m.datum[i],m.area[i])[0]-geometry(*ls[i][:2],m.datum[i],m.area[i])[0]
    for i,raw in enumerate(r['rounding']):
        d=tuple(map(fraction,raw));after=[a+b for a,b in zip(q[i],d)];assert all(abs(v)<F(1,MOM) for v in d) and all(b==F(int(a*MOM),MOM) for a,b in zip(q[i],after));q[i]=after
    for name,(k,c),(kk,d),v in r['dry']:
        i=idx[k];v=fraction(v);assert k==kk and (c,d)==(1,0) and v/NG==stock[i][1];stock[i][1]-=v/NG;stock[i][0]+=v/NG;tx[name]=(i,i,1,0,v)
    opening=copy.deepcopy(carbon);spent={}
    for name,v in r['carbon_payments']:
        i,j,c,d,amt=tx.pop(name);assert 0<=v<=amt
        if not name.startswith('dry:'):spent[i,c]=spent.get((i,c),0)+v;assert spent[i,c]<=opening[keys[i]][c]
        else:assert v<=carbon[keys[i]][c]
        carbon[keys[i]][c]-=v;carbon[keys[j]][d]+=v
    assert not tx
    for k,vals,tag in r['reset']:
        i=idx[k];sw,pw,ss=map(fraction,vals);water[i]+=sw;pore[i]+=pw;stock[i][1]-=ss;q[i]=[F(0),F(0)];assert carbon[k][1]==tag;carbon[k][1]=0
    assert carbon==new['carbon']
    for i,v in enumerate(y):assert (water[i],*q[i],pore[i],*stock[i])==(v[0],*v[1:3],ns[i][2],mass(ns[i][0]+ns[i][1]),v[3])
    for j in (1,2):assert sum(v[j] for v in y)-sum(v[j] for v in x)==sum(fraction(a[j-1]) for a in r['impulse'])
    return gross,err,cancel


def stats(m,s,r):
    x,ls=m.validate(s);vs=[v for row in x for v in row]+[v for a,b,p in ls for v in [p]+[v for _,v in a+b]]
    return dict(bits=max(v.denominator.bit_length() for v in vs),state_bytes=len(canonical(s)),receipt_bytes=len(canonical(r)))


class Tests(unittest.TestCase):
    def test_feedback(self):
        rng=random.Random(58);counts=defaultdict(int)
        for _ in range(3000):
            opening={0:(F(rng.randrange(30),7*NG),F(0)),1:(F(0),F(0))};rows=[('E',0,0,0,1,F(rng.randrange(20),13*NG)),('B',0,1,0,0,F(rng.randrange(20),17*NG)),('back',1,0,0,0,F(10,NG))];old={debt_key(r):rng.randrange(1,SUB) for r in rows};p,n,rec=bounded_pay(opening,rows,old);assert (p,n,rec)==bounded_pay(opening,rows[::-1],old);assert sum(v[-1] for v in p if v[1]==0)<=opening[0][0] and next(r[-1] for r in p if r[0]=='back')==0
            for k,a,o,q,v,z,mode in rec:assert a+o==q*SUB+v+z and 0<=v<SUB and z>=0;counts[mode]+=1
        assert counts['floor_cap'] and counts['feedback']; print('CAPS',dict(counts))

    def test_durable(self):
        for f in (1,2):
            _,source=snapshot(f);m=BoundedSurface(source,frozenset({(1,1),(2,2)}));s=m.initial
            with tempfile.TemporaryDirectory() as d:
                db=Path(d)/'candidate.sqlite';l=Ledger(db,s,m);h=token(l.genesis());old=s
                for _ in range(3):
                    req=dict(opening=pin(old),dt_ns=1000000);h=l.commit(h,'advance',req);b=l.verify(h);audit(m,old,b['state'],b['receipt']);old=b['state']
                before=db.read_bytes()
                with self.assertRaises(ValueError):l.commit(h,'advance',req)
                assert before==db.read_bytes() and l.db.execute('pragma integrity_check').fetchone()==('ok',);l.close();l=Ledger(db,s,m);assert l.verify(h)==b;l.close()
            print('DURABLE',f,h)


if __name__=='__main__':unittest.main(verbosity=2)
