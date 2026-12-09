import math, sqlite3, tempfile, unittest
from contextlib import closing
from pathlib import Path
from src.frame_mapping import *
from tools.experiment_m0r07 import BASE, S, graph, Z

class MappingTests(unittest.TestCase):
    def setUp(self):
        self.m=ClockMapping('fixture-1',(Segment(BASE,BASE+4_000_000,10,2,1),Segment(BASE+5_000_000,BASE+9_000_000,10_000_000,1,2)))
    def test_deep_time_exact(self):
        for d in (0,1,1_000_000,3_999_999,5_000_000,7_000_000,8_999_998):
            s=S.advance(d);e=self.m.to_external(s);self.assertEqual(self.m.to_world(e),s);self.assertEqual(e,self.m.to_external(s,indexed=False));self.assertEqual(s,self.m.to_world(e,indexed=False))
        self.assertEqual(self.m.to_external(S.advance(1_000_000)).ns-self.m.to_external(S).ns,2_000_000)
    def test_reject_gap_fraction_scale(self):
        for d in (-1,4_000_000,4_999_999,5_000_001,9_000_000):
            with self.assertRaises(ValueError): self.m.to_external(S.advance(d))
        for n in (0,11,8_000_010,10_000_000+2_000_000):
            with self.assertRaises(ValueError): self.m.to_world(ExternalStamp(EXTERNAL,n,self.m.mapping_id))
        for scale in ('UTC','TDB','TT'):
            with self.assertRaises(ValueError): ExternalStamp(scale,0,self.m.mapping_id)
        with self.assertRaises(ValueError): self.m.to_world(S)
        with self.assertRaises(ValueError): self.m.to_external(ExternalStamp(EXTERNAL,10,self.m.mapping_id))
    def test_mapping_identity(self):
        a=self.m.to_external(S)
        b=ClockMapping(self.m.version,(Segment(BASE,BASE+4_000_000,11,2,1),))
        self.assertNotEqual(b.mapping_id,self.m.mapping_id)
        with self.assertRaises(ValueError): b.to_world(a)
        self.assertEqual(ClockMapping(self.m.version,list(self.m.segments)).mapping_id,self.m.mapping_id)
    def test_manifest_and_endpoints(self):
        edge=ClockMapping('edge',(Segment(MAX_NS,MAX_NS+1,MAX_NS),));s=Stamp(EPOCH,MAX_NS)
        self.assertEqual(edge.to_world(edge.to_external(s)),s)
        for args in ((0,0,0),(0,1,0,1,2),(0,2,MAX_NS),(0,2,0,2,2),(True,2,0)):
            with self.assertRaises(ValueError): Segment(*args)
        for rows in ((Segment(0,5,0),Segment(4,8,6)),(Segment(0,5,10),Segment(5,8,9))):
            with self.assertRaises(ValueError): ClockMapping('x',rows)
        with self.assertRaises(AttributeError): self.m.version='other'
    def test_sqlite_reopen(self):
        from dataclasses import asdict
        import json
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'mapping.db';rows=[(self.m.version,json.dumps([asdict(x) for x in self.m.segments]),*S.advance(d).encode(),str(self.m.to_external(S.advance(d)).ns)) for d in (0,1_000_000,7_000_000)]
            with closing(sqlite3.connect(p)) as db:
                db.execute('CREATE TABLE fixture(version TEXT, manifest TEXT, epoch TEXT, tick TEXT, mapped TEXT) STRICT');db.executemany('INSERT INTO fixture VALUES(?,?,?,?,?)',rows);db.commit()
            with closing(sqlite3.connect(p)) as db:
                self.assertEqual(db.execute('SELECT * FROM fixture ORDER BY tick').fetchall(),rows)
                for ver,manifest,e,t,external in db.execute('SELECT * FROM fixture'):
                    m=ClockMapping(ver,tuple(Segment(**x) for x in json.loads(manifest)));s=Stamp.decode(e,t);self.assertEqual(m.to_external(s).ns,int(external));self.assertEqual(m.to_world(ExternalStamp(EXTERNAL,int(external),m.mapping_id)),s)

class EarthTests(unittest.TestCase):
    def near(self,a,b,tol=1e-7):
        self.assertLessEqual(max(abs(x-y) for x,y in zip(a,b)),tol)
    def test_reference_axes(self):
        g=EarthLocal(S,0,0,0);self.assertEqual(g.origin,(6378137,0,0));self.assertEqual(g.to_ecef((1,2,3),S),(6378140,1,2));self.assertEqual(g.to_enu((6378140,1,2),S),(1,2,3))
        self.near(EarthLocal(S,90,0,0).origin,(0,0,6356752.314245179));self.near(EarthLocal(S,-90,90,0).origin,(0,0,-6356752.314245179));self.near(EarthLocal(S,0,45,0).origin,(A/math.sqrt(2),A/math.sqrt(2),0))
        self.near(EarthLocal(S,45,45,0).origin,(3194419.1450605746,3194419.145060574,4487348.408865919))
    def test_local_roundtrip_distance(self):
        for lat,lon,h in ((0,0,0),(45,45,100),(89.999,179.999,0),(-89.999,-179.999,-100),(90,90,0),(-90,0,0),(0,180,100000)):
            g=EarthLocal(S,lat,lon,h)
            for i,row in enumerate(g.basis):
                for j,col in enumerate(g.basis): self.assertAlmostEqual(math.fsum(x*y for x,y in zip(row,col)),float(i==j),delta=1e-14)
            for v in ((.01,0,0),(0,.01,0),(0,0,.01),(123,-456,789),(99000,0,0),(100000,0,0)):
                p=g.to_ecef(v,S);self.near(g.to_enu(p,S),v);self.assertAlmostEqual(math.dist(p,g.origin),math.hypot(*v),delta=1e-7)
    def test_date_line_and_pole(self):
        a,b=EarthLocal(S,89,180,0),EarthLocal(S,89,-180,0);self.assertEqual((a.origin,a.basis),(b.origin,b.basis))
        a,b=EarthLocal(S,90,0,0),EarthLocal(S,90,90,0);self.assertEqual(a.origin,b.origin);self.assertEqual(a.basis[0],(0,1,0));self.assertEqual(b.basis[0],(-1,0,0))
    def test_rejections(self):
        for lat,lon,h in ((91,0,0),(0,181,0),(0,0,100001),(0,0,float('nan')),(True,0,0)):
            with self.assertRaises(ValueError): EarthLocal(S,lat,lon,h)
        g=EarthLocal(S,0,0,0)
        for v in ((100001,0,0),(float('inf'),0,0),(0,0,True)):
            with self.assertRaises(ValueError): g.to_ecef(v,S)
        with self.assertRaises(ValueError):g.to_enu((10**25,0,0),S)
        with self.assertRaises(ValueError):g.to_ecef((0,0,0),S.advance(1))
    def test_exact_cosmic_fixture_retained(self):
        from fractions import Fraction as Q
        from src.spacetime import sub
        g=graph();p=g.transform('room','cosmic',Z,Z,S)[0];q=g.transform('room','cosmic',(Q(1,100),0,0),Z,S)[0];self.assertEqual(sum(x*x for x in sub(q,p)),Q(1,10000))
