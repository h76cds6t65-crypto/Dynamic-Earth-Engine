import copy,unittest
from src.m0 import digest,Rejected,MAX
from src.estuary_interface_candidate import PreparedOutlet,step,FIELDS
from tools.experiment_m0r155_estuary import fixture,science

class Estuary(unittest.TestCase):
    def test_science(self):
        records,_=science();self.assertEqual(len(records),205)
        self.assertTrue(all(not any(r['result']['residual'].values()) for r in records))
    def test_known_export(self):
        _,_,_,p,s,pin=fixture(water=100,known=0)
        s['river_known']['nitrate_pmol']=33;s['river_known']['heat_nj']=200
        r=p.export(s,digest(s),50,2,3)
        self.assertEqual(r['transfer']['nitrate_pmol'],16);self.assertEqual(r['river_known']['nitrate_pmol'],17)
        self.assertEqual(r['transfer']['heat_nj'],100);self.assertEqual(r['network_water_ng'][p.outlet],50)
        self.assertEqual(r['ocean']['lower'],s['ocean']['lower'])
        self.assertEqual(r['before_total']['water_ng'],sum(dict(p.water).values())+sum(v['water_ng'] for v in s['ocean'].values()))
    def test_bad_bindings(self):
        rows,prior,r,p,s,pin=fixture(water=100)
        for outlet,classification in ((p.outlet,'CLOSED_LAKE'),('n0','SEA_OUTLET')):
            with self.assertRaises(Rejected):PreparedOutlet(rows,prior,r,outlet,classification,s['context'])
        rr=copy.deepcopy(r);rr['after_ng'][p.outlet]+=1
        with self.assertRaises(Rejected):PreparedOutlet(rows,prior,rr,p.outlet,'SEA_OUTLET',s['context'])
        for k in ('world','frame','grid','version','boundary','clock','river_support','ocean_support'):
            z=copy.deepcopy(s);z['context'][k]+='-other'
            with self.assertRaises(Rejected):p.export(z,digest(z),1,2,3)
        z=copy.deepcopy(s);z['tick']=3
        with self.assertRaises(Rejected):p.export(z,digest(z),1,2,3)
        with self.assertRaises(Rejected):p.export(s,pin,1,3,4)
        z=copy.deepcopy(s);z['route_pin']='unrelated'
        with self.assertRaises(Rejected):p.export(z,digest(z),1,2,3)
    def test_invalid_stocks(self):
        _,_,_,p,s,pin=fixture(water=100)
        for k in ('heat_nj','dic_pmol_c','nitrate_pmol','salt_ng'):
            z=copy.deepcopy(s);del z['river_known'][k]
            with self.assertRaises(Rejected):p.export(z,digest(z),1,2,3)
        for k,v in [('heat_nj',None),('o2_pmol',True),('nitrate_pmol',-1),('salt_ng',1),('phosphate_pmol',MAX+1)]:
            z=copy.deepcopy(s);z['river_known'][k]=v
            with self.assertRaises(Rejected):p.export(z,digest(z),1,2,3)
        z=copy.deepcopy(s);z['basis']['heat_nj']='actual_enthalpy'
        with self.assertRaises(Rejected):p.export(z,digest(z),1,2,3)
        z=copy.deepcopy(s);z['river_known']['heat_nj']+=1
        with self.assertRaises(Rejected):p.export(z,pin,1,2,3)
        with self.assertRaises(Rejected):p.export(s,pin,101,2,3)
        _,_,_,p,s,pin=fixture(water=0,known=0);s['river_known']['dic_pmol_c']=1
        with self.assertRaises(Rejected):p.export(s,digest(s),0,2,3)
    def test_prepared_isolation(self):
        rows,prior,r,p,s,pin=fixture(water=100);a=p.export(s,pin,1,2,3)
        rows.clear();prior.clear();r.clear();self.assertEqual(a,p.export(s,pin,1,2,3))
        with self.assertRaises(AttributeError):p.tick=3
        a['network_water_ng'][p.outlet]=0;self.assertEqual(p.export(s,pin,1,2,3)['network_water_ng'][p.outlet],99)
