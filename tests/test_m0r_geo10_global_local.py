import copy, math, unittest, threading
from concurrent.futures import ThreadPoolExecutor
from src import globe_local_candidate as x, m0_v19 as w, road_land
from src.m0 import digest,Rejected
from src.terrain_bundle_candidate import Builder
from tools.experiment_m0r79_global_local import worlds,local,SOURCE,T

class GlobalLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=SOURCE.read_bytes();cls.ws=list(worlds());bs=[Builder(s,i,digest(s)) for f,i,s,n,r in cls.ws]
        cls.entries=[[(f,local(b,s if j==0 else n,i)) for (f,i,s,n,r),b in zip(cls.ws,bs)] for j in (0,1)]
        cls.a=x.assemble(cls.raw,cls.entries[0],'0');cls.b=x.assemble(cls.raw,cls.entries[1],str(T))
    def test_frames(self):
        f=x.frame('eq',0,0);self.assertEqual(x.forward(f,(1,2,3)),(6371003.,1.,2.));self.assertEqual(x.inverse(f,(6371003.,1.,2.)),(1.,2.,3.))
        f=x.frame('east',0,90);self.assertLess(math.dist(x.forward(f,(1,2,3)),(-1.,6371003.,2.)),1e-7)
        self.assertEqual(x.frame('p',0,180),x.frame('p',0,-180))
        for lat,lon in [(90,0),(-90,0),(0,float('nan'))]:self.assertRaises(Rejected,x.frame,'bad',lat,lon)
    def test_index_and_ids(self):
        aa=self.a['patches'];bb=self.b['patches'];ids=[]
        for k,p in aa.items():
            q=p['projection'];self.assertEqual(q['frame_hash'],bb[k]['projection']['frame_hash']);self.assertEqual([v['id'] for v in q['cells'].values()],[v['id'] for v in bb[k]['projection']['cells'].values()]);ids.extend(v['id'] for v in q['cells'].values())
            for v in q['vertices']:self.assertLess(math.dist(x.inverse(q['frame'],v['ecef_m']),v['enu_m']),1e-7)
        self.assertEqual(len(set(ids)),200);self.assertEqual(len(self.a['selected_parents']),8)
        dateline=aa['civil-dateline']['projection']['vertices'];self.assertEqual({v['child']%180 for v in dateline},{0,179});self.assertTrue(all(v['child']//180==89 for v in aa['natural-polar']['projection']['vertices']))
    def test_missing_mixed_and_duplicate(self):
        for entries,tick in [([], '0'),([self.entries[0][0],self.entries[1][1]],'0'),([self.entries[0][0]]*2,'0'),([self.entries[0][0],(x.frame('other',1,2),self.entries[0][0][1])],'0')]:self.assertRaises(Rejected,x.assemble,self.raw,entries,tick)
        self.assertRaises(ValueError,x.assemble,b'wrong',self.entries[0],'0')
    def test_corruption(self):
        for change in [lambda a:a['patches']['civil-dateline']['projection']['cells']['r0c0'].update(parent=0),lambda a:a['patches']['civil-dateline']['local']['civil']['content'].update(villages={}),lambda a:a['static'].update(radius_m=1),lambda a:a['selected_parents'].clear()]:
            a=copy.deepcopy(self.a);change(a);self.assertRaises(Rejected,x.validate,self.raw,a)
    def test_publish(self):
        p=x.Publisher(self.raw);a=p.publish(self.a,None);old=p.read();bad=x.assemble(self.raw,[(x.frame('civil-dateline',1,2),self.entries[1][0][1]),self.entries[1][1]],str(T))
        for obj,parent in [(bad,a),(self.b,'bad')]:self.assertRaises(Rejected,p.publish,obj,parent);self.assertEqual(p.read(),old)
        b=p.publish(self.b,a);self.assertRaises(Rejected,p.publish,self.a,b);self.assertEqual(p.view('civil-dateline')['catalog_hash'],b);self.assertEqual(p.view()['selected_parents'],[]);self.assertRaises(Rejected,p.view,'absent')
        detached=p.read()[1];detached['patches'].clear();self.assertEqual(p.read()[0],b)
    def test_concurrent(self):
        p=x.Publisher(self.raw);a=p.publish(self.a,None);bar=threading.Barrier(2)
        def attempt(_):
            bar.wait()
            try:return p.publish(self.b,a)
            except Rejected:return 'reject'
        with ThreadPoolExecutor(2) as e:out=list(e.map(attempt,range(2)))
        self.assertEqual(out.count('reject'),1)
    def test_road_geometry(self):
        s=w.genesis();i=w.identity('civil');f=x.frame('road',20,30)
        for actor,project,village,plot in [('alice','A-road','A','r3c2'),('bob','B-road','B','r3c3')]:s,_=w.apply(actor,w.command(project,s['version'],'build',project_id=project,village=village,plot=plot,kind='road'),s)
        s,_=w.apply('coordinator',w.command('finish',s['version'],'step',to=road_land.CYCLE),s);d=digest(s);b=local(Builder(s,i,d),s,i);q=x.project(f,b);self.assertEqual(len(q['road_links']),1);self.assertEqual(q['road_links'][0]['cells'],['road:r3c2','road:r3c3']);self.assertEqual(len(q['road_links'][0]['points']),3);self.assertEqual(digest(s),d)
