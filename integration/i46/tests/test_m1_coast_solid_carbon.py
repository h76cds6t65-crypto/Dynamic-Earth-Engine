"""I46 opt-in integration tests; original formal E017/E018 not claimed."""
import copy, json, random, tempfile, unittest
from pathlib import Path
from src import m1_coast_durable as d
from src import m1_coast_solid_carbon as c
from src.r02_epoch_ledger import Ledger, token, pin
from m1_coast_transport import Transport

class Integration(unittest.TestCase):
    def test_group_budget_and_rounding(self):
        rng=random.Random(46)
        for _ in range(3000):
            stock=rng.randrange(1,100000); tag=rng.randrange(stock+1)
            a=rng.randrange(stock+1); b=rng.randrange(stock-a+1)
            moves=[('a',a),('b',b)]
            got=c.allocate(stock,tag,moves)
            self.assertEqual(sum(got),tag*(a+b)//stock)
            self.assertEqual(got,c.allocate(stock,tag,moves[::-1])[::-1])
            self.assertTrue(all(0<=x<=y for x,y in zip(got,(a,b))))
        self.assertEqual(c.allocate(3,2,[('a',1),('b',2)]),[1,1])
        self.assertEqual(c.allocate(0,0,[('a',0)]),[0])
        with self.assertRaises(ValueError):c.allocate(10,5,[('a',6),('b',5)])
        with self.assertRaises(ValueError):c.allocate(10,11,[])
        with self.assertRaises(ValueError):c.allocate(10,5,[('a',1),('a',1)])

    def test_synthetic_exchange_and_no_incoming_credit(self):
        mass=[[100,20],[80,30]];tags=[[10,4],[40,15]];old=copy.deepcopy((mass,tags))
        def row(kind,i,j,axis,n):return dict(kind=kind,i=i,j=j,axis=axis,amount_ng=n)
        r=dict(solid=[row('E',0,0,-1,20),row('D',1,1,-1,10),row('B',0,1,0,10),row('T',1,0,0,10),row('dry',0,0,-1,50)],coast={'rows':[dict(id='b',solid_out_ng=10)]})
        m,t,e,l=c.microstep(mass,tags,r,{'a':0,'b':1})
        self.assertEqual(m,[[120,0],[100,0]])
        self.assertEqual(sum(map(sum,t))+e,sum(map(sum,tags)))
        self.assertEqual(e,5);self.assertTrue(all(l['nonzero_carbon_payments'].values()))
        self.assertEqual((mass,tags),old)
        bad=copy.deepcopy(r);bad['solid'][1]['amount_ng']=31
        with self.assertRaises(ValueError):c.microstep(mass,tags,bad,{'a':0,'b':1})
        bad=copy.deepcopy(r);bad['solid'].append(bad['solid'][0])
        with self.assertRaises(ValueError):c.microstep(mass,tags,bad,{'a':0,'b':1})
        bad=copy.deepcopy(r);bad['coast']['rows'][0]['solid_out_ng']=9
        with self.assertRaises(ValueError):c.microstep(mass,tags,bad,{'a':0,'b':1})
        self.assertEqual((mass,tags),old)

    def test_actual_pinned_coast_and_atomic_replay(self):
        summaries=[]
        with tempfile.TemporaryDirectory() as tmp,Transport():
            for f in (1,2):
                g=d.genesis(f);tags=[[a*(i%7+1)//100,0] for i,(a,b) in enumerate(c.carriers(g))]
                init=c.initial(g,tags);p=Path(tmp)/f'f{f}.db';l=c.SolidCarbonLedger(p,init,c.SolidCarbonModel());h=token(l.genesis());totals={k:0 for k in ('E','D','B','T','dry','ocean')}
                opening=init
                for kind,arg in [('sea_level',5000),('sea_level',0)]+[('advance',10_000_000)]*(5 if f==1 else 3):
                    key=f'i46-carbon-{opening["physical"]["version"]+1}'
                    if kind=='advance':
                        req=dict(opening=pin(opening),dt_ns=arg);cmd=d.command(f,key,opening['physical']['version'],'step',to=opening['physical']['tick']+arg)
                    else:
                        req=dict(opening=pin(opening),level_mm=arg);cmd=d.command(f,key,opening['physical']['version'],'sea_level',level_mm=arg)
                    expected,er=d.apply('coordinator',cmd,opening['physical'],f)
                    h=l.commit(h,kind,req);result=l.verify(h)
                    self.assertEqual(result['state']['physical'],expected)
                    self.assertEqual(result['receipt']['physical'],er)
                    self.assertEqual(result['tick'],expected['tick'])
                    s=result['state'];self.assertEqual(sum(map(sum,s['carbon']))+s['exported_carbon_ng'],s['initial_carbon_ng'])
                    for row in result['receipt']['carbon']['microsteps']:
                        for k,v in row['nonzero_carbon_payments'].items():totals[k]+=v
                    opening=s
                before=p.read_bytes()
                with self.assertRaises(ValueError):l.commit(h,kind,req)
                self.assertEqual(p.read_bytes(),before)
                l.close();l=c.SolidCarbonLedger(p,init,c.SolidCarbonModel());self.assertEqual(l.verify(h),result)
                self.assertEqual(l.db.execute('pragma integrity_check').fetchall(),[('ok',)])
                self.assertEqual(l.db.execute('pragma foreign_key_check').fetchall(),[])
                l.close()
                summaries.append(dict(factor=f,tick_ns=result['tick'],commands=result['seq'],head=h[-1],initial_carbon_ng=s['initial_carbon_ng'],exported_carbon_ng=s['exported_carbon_ng'],residual_ng=0,nonzero=totals))
        print('ACTUAL_COAST',json.dumps(summaries,sort_keys=True))
        self.assertTrue(all(sum(x['nonzero'][k] for x in summaries)>0 for k in ('E','D','B','T','ocean')))

if __name__=='__main__':unittest.main(verbosity=2)
