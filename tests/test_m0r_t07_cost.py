import gzip, json, unittest
from fractions import Fraction as F
from src.mixed_ledger_candidate import Ledger,line,decode
from tools.experiment_m0r98_cost import workload,validate

class Cost(unittest.TestCase):
    def test_exact_encoding(self):
        value={'positive':F(2**15000+1,2**15001+3),'negative':F(-7,9),'zero':F(0)}
        self.assertEqual(json.loads(line(value),object_hook=decode),value)
    def test_stream_bytes(self):
        a,b=Ledger(False),Ledger(True)
        for i in range(10):
            value={'i':i,'x':F(i,7)};a.append(value);b.append(value)
        self.assertEqual(a.finish(),b.finish());self.assertLess(b.max_pending,a.max_pending)
    def test_closed(self):
        a=Ledger(True);a.append({'a':1});a.finish()
        with self.assertRaises(ValueError):a.append({'a':2})
        with self.assertRaises(ValueError):a.finish()
    def test_all_arms(self):
        base,ops,raw=workload(4,'checker',2,False,False)
        self.assertTrue(validate(raw,base))
        for c,s in ((True,False),(False,True),(True,True)):
            result,cost,data=workload(4,'checker',2,c,s)
            self.assertEqual(result,base);self.assertEqual(data,raw)
            self.assertTrue(validate(data,result))
            if c:self.assertLess(cost['counts'][0],ops['counts'][0])
            if s:self.assertLess(cost['max_pending_raw_bytes'],ops['max_pending_raw_bytes'])
    def test_prefix_and_growth(self):
        a,_,_=workload(4,'coarse',2,True,True);b,_,_=workload(4,'coarse',4,True,True)
        self.assertEqual(a['stats'],b['stats'][:2]);self.assertGreater(b['stats'][-1]['denominator_max_bits'],a['stats'][-1]['denominator_max_bits'])
    def test_receipt_independent_per_cell(self):
        s,_,data=workload(4,'checker',3,True,True)
        rows=[json.loads(r,object_hook=decode) for r in gzip.decompress(data).splitlines()]
        old=rows[0]['columns'];keys=rows[0]['keys'];water=rows[0]['water']
        for r in rows[1:]:
            self.assertEqual(r['old'],water);d=[F(0)]*len(keys)
            for (i,j,_),f in zip(r['water_faces'],r['solid_faces']):
                d[i]-=f
                if j is not None:d[j]+=f
                else:self.assertEqual(f,0)
            for i,k in enumerate(keys):
                v=r['source'][k];a,b=v['before'],v['after'];e,p=v['eroded'],v['deposited']
                self.assertEqual(a['suspended'],old[k]['suspended']+d[i]);self.assertEqual(a['bed'],old[k]['bed']);self.assertEqual(b['bed'],a['bed']-e+p);self.assertEqual(b['suspended'],a['suspended']+e-p)
                self.assertEqual(v['height_after']-v['height_before'],(p-e)/(a['density']*a['area']))
            old={k:v['after'] for k,v in r['source'].items()};water=r['new']
        self.assertTrue(validate(data,s))
    def test_frozen_parent_rows(self):
        s,_,data=workload(4,'checker',1,True,True)
        row=json.loads(gzip.decompress(data).splitlines()[0],object_hook=decode)
        for k,u in zip(row['keys'],row['water']):
            owner=k.split('/')[0];r,c=map(int,owner[1:].split('c'))
            self.assertEqual(u[0],.1+.002*((r+c)%3))
    def test_invalid(self):
        with self.assertRaises(ValueError):workload(9,'checker',2,True,True)
        with self.assertRaises(ValueError):workload(4,'checker',9,True,True)
