import unittest,tempfile,copy
from pathlib import Path
from fractions import Fraction as F
from src.r02_epoch_morph import MorphModel,unpack,state_for
from src.r02_epoch_ledger import Ledger,pin,token,canonical
from src.r02_integer_subcycle import physical_step,genesis,SubcycleEpoch
from src.r02_integer_solid_epoch import IntegerSolidEpoch,carrier_map
from test_r02_integer_solid_epoch import fixture

DT=500000

def wet():
    pair,s=fixture(False);_,m,x,b,p,d=unpack(s['physical'])
    x=tuple((v[0]*(1+F(i%3,10)),v[0]*F(1,20),F(0),v[3]) for i,v in enumerate(x))
    base=state_for(pair,0,0,x,b,p,d);tags={k:[int(v)//7 for v in row] for k,row in carrier_map(base)[2].items()}
    return genesis(base,tags)

def req(s,ratio,dt=DT):return dict(opening=pin(s),dt_ns=dt,ratio=ratio)

class SubcycleTests(unittest.TestCase):
    def test_ratio1_reference(self):
        s=wet();old=s['physical'];n,r=physical_step(old,DT,1)
        want,receipt=MorphModel()(old,'advance',dict(opening=pin(old),dt_ns=DT))
        self.assertEqual(n,want);self.assertEqual({k:v for k,v in r.items() if k!='sync'},receipt)
        legacy=dict(s,model='i48-r02-solid-ng-v1');z,rr=IntegerSolidEpoch()(legacy,'advance',dict(opening=pin(legacy),dt_ns=DT))
        t,tr=SubcycleEpoch()(s,'advance',req(s,1));self.assertEqual(t['carbon'],z['carbon']);self.assertEqual(tr['carbon'],rr['carbon'])

    def test_persistent_ratio2(self):
        s=wet();initial=copy.deepcopy(s);model=SubcycleEpoch();total=s['initial_carbon_ng'];mixed=0;changes=0;payments=0;cf=0
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.db';l=Ledger(path,s,model);h=token(l.genesis())
            for _ in range(2):
                old=l.verify(h)['state'];q=req(old,2);h=l.commit(h,'advance',q);body=l.verify(h);new=body['state'];r=body['receipt'];a=r['physical']['sync'];mixed+=a['nonzero_mixed_steps'];changes+=a['coarse_mid_changes'];cf=max(cf,a['max_cfl']);payments+=sum(v for row in r['carbon']['payments'] for _,v in row)
                self.assertEqual(sum(map(sum,new['carbon'].values())),total);self.assertEqual(h[2],new['physical']['tick']);self.assertEqual(a['ratio'],2);self.assertTrue(a['mixed'])
                before=path.read_bytes()
                for invalid in (q,req(new,3),req(new,2,DT+1)):
                    with self.assertRaises(ValueError):l.commit(h,'advance',invalid)
                    self.assertEqual(path.read_bytes(),before)
            self.assertEqual(h[:3],(2,0,2*DT));self.assertGreater(mixed,0);self.assertGreater(changes,0);self.assertGreater(payments,0)
            self.assertEqual(l.db.execute('pragma integrity_check').fetchone(),('ok',));l.close();l=Ledger(path,s,model);self.assertEqual(l.verify(h),body);l.close();self.assertEqual(s,initial)
        print('RATIO2',mixed,changes,payments,cf,total,h)

    def test_reference_screen(self):
        # Predeclared local screen: L1 differences / opening total for extensive
        # surface water, suspended sediment, bed, pore and solid carbon <=1%.
        # Not the original coastal convergence or continuum reference.
        s=wet();m=SubcycleEpoch();a=s;b=s;c=s
        for _ in range(2):a,_=m(a,'advance',req(a,2));b,_=m(b,'advance',req(b,1))
        for _ in range(4):c,_=m(c,'advance',req(c,1,DT//2))
        def components(s):
            _,_,x,bed,pore,_=unpack(s['physical']);return [tuple(v[0] for v in x),tuple(v[3] for v in x),bed,pore,tuple(v for k in sorted(s['carbon']) for v in s['carbon'][k])]
        opening=components(s);results=[]
        for candidate in (a,b):
            ratios=[]
            for i,(x,y,o) in enumerate(zip(components(candidate),components(c),opening,strict=True)):
                scale=sum(o) or sum(opening[0]);err=sum(abs(v-w) for v,w in zip(x,y,strict=True))/scale
                self.assertLessEqual(err,F(1,100));ratios.append(float(err))
            results.append(ratios)
        print('REFERENCE_SCREEN',results)

if __name__=='__main__':unittest.main(verbosity=2)
