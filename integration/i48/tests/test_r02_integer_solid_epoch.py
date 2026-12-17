import unittest,tempfile,copy
from pathlib import Path
from dataclasses import replace
from fractions import Fraction as F
from src.r02_independent_support import Patch
from src.r02_epoch_morph import MorphModel,state_for,support
from src.r02_epoch_physics import patch_wire
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import Ledger,pin,token,canonical
from src.r02_integer_solid_epoch import IntegerSolidEpoch,initial,carrier_map,stage


def fixture(compatible=True):
    a=Patch('a',2,2,1000,(0,0),frozenset({(0,0)}));b=Patch('b',2,2,1000,(4000,0),frozenset());pair=(a,b)
    m=support(pair)[1];area=tuple(map(F,m.areas))
    x=tuple((v/4,v/100 if compatible else F(0),F(0),v/16) if not compatible or k.startswith('b:') else (F(0),)*4 for k,v in zip(m.keys,area))
    d=tuple(F(2) if compatible and k.startswith('a:') else F(0) for k in m.keys)
    physical=state_for(pair,0,0,x,tuple(v*2 for v in area),tuple(F(0) for v in area),d)
    tags={k:[int(v)//7 for v in row] for k,row in carrier_map(physical)[2].items()}
    return pair,initial(physical,tags)


def request(s,kind,pair=None):
    if kind=='advance':return dict(opening=pin(s),dt_ns=500000)
    return dict(opening=pin(s),patches=[patch_wire(v) for v in pair],budget=wire(F(100)))


class IntegerEpochTest(unittest.TestCase):
    def test_closed_loop(self):
        pair,s=fixture();dest=(replace(pair[0],mask=pair[0].mask|{(1,1)}),pair[1]);opening=copy.deepcopy(s)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'candidate.sqlite';ledger=Ledger(path,s,IntegerSolidEpoch());h=token(ledger.genesis());counts=[];paid=[]
            for kind,target in [('advance',None),('remap',dest),('advance',None),('remap',pair),('advance',None)]:
                old=ledger.verify(h)['state'];q=request(old,kind,target);ref=MorphModel()(old['physical'],kind,dict(q,opening=pin(old['physical'])))
                h=ledger.commit(h,kind,q);body=ledger.verify(h);new=body['state'];self.assertEqual((new['physical'],body['receipt']['physical']),ref)
                self.assertEqual(sum(map(sum,new['carbon'].values())),s['initial_carbon_ng']);self.assertEqual((h[1],h[2]),(new['physical']['epoch'],new['physical']['tick']))
                counts.append(len(new['carbon']));paid.append(sum(v for row in body['receipt']['carbon'].get('payments',[]) for _,v in row))
                before=path.read_bytes()
                with self.assertRaises(ValueError):ledger.commit(h,kind,q)
                self.assertEqual(path.read_bytes(),before)
            self.assertEqual(counts,[15,22,22,15,15]);self.assertEqual(h[:3],(5,2,1500000));self.assertTrue(all(paid[i]>0 for i in (0,2,4)))
            self.assertEqual(ledger.db.execute('PRAGMA integrity_check').fetchone(),('ok',));ledger.close()
            ledger=Ledger(path,s,IntegerSolidEpoch());self.assertEqual(ledger.verify(h),body)
            forged=copy.deepcopy(body);k=next(k for k,v in forged['state']['carbon'].items() if v[0]>0);forged['state']['carbon'][k][0]-=1
            ledger.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(pin(forged),canonical(forged),h[0]))
            with self.assertRaisesRegex(ValueError,'event replay mismatch'):ledger.verify(token(forged))
            ledger.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(pin(body),canonical(body),h[0]));self.assertEqual(ledger.verify(h),body);ledger.close();self.assertEqual(s,opening)
            print('CLOSED_LOOP',counts,'paid_ng',paid,'total_ng',s['initial_carbon_ng'],'head',h)

    def test_evolved_heterogeneity_reject(self):
        pair,s=fixture(False);dest=(replace(pair[0],mask=pair[0].mask|{(1,1)}),pair[1])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'candidate.sqlite';l=Ledger(path,s,IntegerSolidEpoch());h=token(l.genesis())
            h=l.commit(h,'remap',request(s,'remap',dest));h=l.commit(h,'advance',request(l.verify(h)['state'],'advance'))
            body=l.verify(h);self.assertTrue(sum(v for row in body['receipt']['carbon']['payments'] for _,v in row)>0);before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'heterogeneous bed/datum merge'):l.commit(h,'remap',request(body['state'],'remap',pair))
            self.assertEqual(path.read_bytes(),before);self.assertEqual(l.verify(h),body);l.close()

    def test_donor_and_capacity(self):
        m={'a':(F(1),F(0)),'b':(F(0),F(0))};t={'a':[1,0],'b':[0,0]};before=copy.deepcopy((m,t))
        with self.assertRaisesRegex(ValueError,'integer child capacity'):stage(m,t,[('x',('a',0),('b',0),F(1,2))])
        with self.assertRaisesRegex(ValueError,'opening donor budget'):stage(m,t,[('x',('a',0),('b',0),F(2))])
        with self.assertRaisesRegex(ValueError,'opening donor budget'):stage(m,t,[('x',('a',0),('b',0),F(1)),('y',('b',0),('a',0),F(1))])
        self.assertEqual((m,t),before)
        self.assertEqual(stage(m,t,[('x',('a',0),('b',0),F(1))])[1],{'a':[0,0],'b':[1,0]})

if __name__=='__main__':unittest.main(verbosity=2)
