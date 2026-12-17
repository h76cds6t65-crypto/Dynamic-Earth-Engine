import copy,random,unittest
from dataclasses import replace
from fractions import Fraction as F
from src.r02_independent_support import Patch
from src.r02_epoch_morph import state_for,support,unpack,MorphModel
from src.r02_epoch_physics import patch_wire
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import pin
from src.r02_integer_solid_remap import integer_partition,carrier_map,remap


def fixture():
    a=Patch('a',2,2,1000,(0,0),frozenset({(0,0)}))
    b=Patch('b',2,2,1000,(4000,0),frozenset())
    pair=(a,b);m=support(pair)[1];area=tuple(map(F,m.areas))
    x=tuple((v/4,F(0),F(0),v/16) for v in area)
    bed=tuple(v*2 for v in area);p=tuple(F(0) for v in area);d=tuple(F(0) for v in area)
    return pair,state_for(pair,0,0,x,bed,p,d)


def req(s,pair):return dict(opening=pin(s),patches=[patch_wire(p) for p in pair],budget=wire(F(0)))


class IntegerRemap(unittest.TestCase):
    def test_partition(self):
        rng=random.Random(47)
        for _ in range(3000):
            caps={str(i):F(rng.randrange(0,1000),rng.randrange(1,10)) for i in range(8)}
            tag=rng.randrange(sum(map(int,caps.values()))+1)
            out=integer_partition(tag,caps)
            self.assertEqual(sum(out.values()),tag)
            self.assertEqual(out,integer_partition(tag,dict(reversed(list(caps.items())))))
            self.assertTrue(all(0<=v<=caps[k] for k,v in out.items()))
        with self.assertRaisesRegex(ValueError,'integer child capacity'):
            integer_partition(1,{'a':F(1,2),'b':F(1,2)})
        self.assertEqual(integer_partition(0,{'a':F(0)}),{'a':0})

    def test_real_refine_coarsen(self):
        pair,s=fixture();_,_,mass=carrier_map(s)
        tags={k:[int(v)//7 for v in row] for k,row in mass.items()};opening=copy.deepcopy((s,tags))
        dest=(replace(pair[0],mask=pair[0].mask|{(1,1)}),pair[1]);q=req(s,dest)
        new,t,r=remap(s,tags,q)
        self.assertEqual((new,r['physical']),MorphModel()(s,'remap',q))
        self.assertEqual(len(t),len(tags)+7);self.assertEqual(len(r['parents']),1)
        self.assertEqual((new['tick'],new['epoch']),(0,1))
        old,t2,r2=remap(new,t,req(new,pair));self.assertEqual(t2,tags)
        self.assertEqual(unpack(old)[2:],unpack(s)[2:]);self.assertEqual(old['epoch'],2)
        self.assertEqual((s,tags),opening)
        with self.assertRaises(ValueError):remap(new,t,q)
        bad=copy.deepcopy(tags);bad[next(iter(bad))][0]=-1
        with self.assertRaises(ValueError):remap(s,bad,q)
        self.assertEqual((s,tags),opening)
        print('REAL_REMAP',len(tags),len(t),len(t2),'carbon_ng',sum(map(sum,tags.values())),'residual_ng',sum(map(sum,t2.values()))-sum(map(sum,tags.values())))

    def test_actual_capacity_reject(self):
        pair,s=fixture();pair0,m,x,b,p,d=unpack(s);k=m.keys.index('a:r1c1')
        bed=list(b);bed[k]=F(1,10**12);s=state_for(pair0,0,0,x,tuple(bed),p,d)
        _,_,mass=carrier_map(s);tags={k:[0,0] for k in mass};tags['a:r1c1'][0]=1
        dest=(replace(pair[0],mask=pair[0].mask|{(1,1)}),pair[1]);before=copy.deepcopy((s,tags))
        with self.assertRaisesRegex(ValueError,'integer child capacity'):remap(s,tags,req(s,dest))
        self.assertEqual((s,tags),before)

if __name__=='__main__':unittest.main(verbosity=2)
