import copy,hashlib,json,sqlite3,sys,unittest
from pathlib import Path
from src.coast_mixed_support import support,view,audit_event,stocks
from src import m1_coast_durable as d, m1_coast_solid_carbon as c
from src.r02_epoch_ledger import pin
from m1_coast_transport import Transport

MASK=frozenset({(1,1),(2,2)})
PINS={1:'8c8454a8d5c35bb25cb7d99ec09e2f3af885408256ef5f8848abc8a12d775002',2:'ae86e3f6060ed8e2a28a6a742f031ecec0fcbd13734af2d2c4db0f7e8d39de8a'}

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def archived(root):
    totals={};results=[]
    for factor,want in PINS.items():
        p=(root/f'f{factor}_carbon.sqlite').resolve();assert sha(p)==want
        m=support(factor,MASK);old=None;counts={};versions=0
        with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
            assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
            for seq,h,raw in db.execute('select seq,hash,body from epoch_events order by seq'):
                e=json.loads(raw);assert h==pin(e) and e['seq']==seq and e['prior']==(None if old is None else pin(old));s=e['state'];v=view(s,m);assert v['source_pin']==pin(s)
                if old is not None:
                    q=audit_event(old['state'],s,e['receipt'],m);versions+=1
                    for k,x in q.items():counts[k]=counts.get(k,0)+x
                old=e
        assert sha(p)==want
        results.append(dict(factor=factor,versions=versions,tick_ns=old['tick'],child_cells=len(m['parents']),native_faces=len(m['faces']),**counts))
    return results

class SupportTests(unittest.TestCase):
    def test_geometry(self):
        for f in (1,2,4):
            n=5*f
            for mask in (frozenset(),MASK,frozenset({(0,0),(n-1,n-1),(0,n//2),(0,n//2-1)})):
                m=support(f,mask);self.assertEqual(len(m['parents']),n*n+7*len(mask));self.assertEqual(len(m['faces']),2*n*(n+1));self.assertEqual(sum(a for _,a in m['parents'].values()),25)
        with self.assertRaises(ValueError):support(1,frozenset({(5,0)}))

    def test_projection_and_actual_receipts(self):
        m=support(1,MASK);g=d.genesis(1);s=c.initial(g,[[mass*(i%7+1)//100,0] for i,(mass,_) in enumerate(c.carriers(g))]);model=c.SolidCarbonModel();total=0;split=0
        with Transport():
            for kind,args in [('sea_level',{'level_mm':5000}),('sea_level',{'level_mm':0}),('advance',{'dt_ns':2000000})]:
                old=copy.deepcopy(s);n,r=model(s,kind,dict(opening=pin(s),**args));q=audit_event(s,n,r,m);total+=q['parent_scalar_checks'];split+=q['nonzero_split_face_water'];v=view(n,m);self.assertEqual(v['activation'],'BLOCKED_NATIVE_OPEN_LAYERED_PHYSICS');self.assertEqual(s,old)
                if kind=='advance':
                    bad=copy.deepcopy(r);bad['physical']['effects'][0]['receipt']['water'][0]['amount_ng']+=1
                    with self.assertRaises(ValueError):audit_event(s,n,bad,m)
                s=n
        self.assertGreater(split,0);self.assertEqual(total,375);print('NEW_ACTUAL',s['physical']['tick'],total,split)

    def test_no_silent_native_activation(self):
        g=d.genesis(1);s=c.initial(g,[[0,0] for _ in g['coast']['cells']]);m=support(1,MASK);v=view(s,m)
        self.assertTrue(v['native_only']['rain_remainders']);self.assertTrue(any(r['sea'] for r in v['cells'].values()));self.assertEqual(v['activation'],'BLOCKED_NATIVE_OPEN_LAYERED_PHYSICS')
        with self.assertRaises(ValueError):view(s,support(2,MASK))

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--archive':print(json.dumps(archived(Path(sys.argv[2])),sort_keys=True))
    else:unittest.main(verbosity=2)
