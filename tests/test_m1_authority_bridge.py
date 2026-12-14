import copy, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from src import m1_authority_bridge as b, m0_v19 as old
from src.m0 import Rejected, canonical, digest

DT=2_500_000


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)

    def tearDown(self): self.tmp.cleanup()

    def test_legacy_authority_exact(self):
        a=old.World(self.root/'old.db',profile='natural'); w=b.World(self.root/'legacy.db','legacy')
        try:
            for i,(op,args) in enumerate([('sea_level',{'level_mm':5000}),('sea_level',{'level_mm':0}),('step',{'to':DT}),('step',{'to':2*DT})]):
                r=a.execute('coordinator',old.command(str(i),i,op,profile='natural',**args),1)
                q=w.execute('coordinator',b.command('legacy',str(i),i,op,**args),1)
                self.assertEqual(r['effects'],q['effects']); self.assertEqual(a.snapshot(),w.snapshot()); self.assertEqual(r['state_hash'],q['state_hash'])
            self.assertEqual(a.verify(),w.verify())
        finally: a.close(); w.close()

    def test_actual_geometry_and_units(self):
        s=b.genesis('physical')['natural']; old_s=b.road_natural.genesis(2)
        for c in s['cells']:
            self.assertAlmostEqual(b.geometry(c)[0],old_s['elevation_mm'][c['id']]/1000,places=12)
            self.assertEqual(sum(m for _,m in c['active']+c['substrate']),old_s['bed_solid_ng'][c['id']])
            self.assertAlmostEqual(b.si(c)['h']+b.si(c)['z'],5.5,places=12)
        self.assertEqual(b.totals(s['cells']),tuple(s['initial_totals_ng']))
        self.assertEqual(s['config']['registry']['active']['owner'],'GEO'); self.assertEqual(s['config']['registry']['pore_ng']['unit'],'ng')

    def test_closed_rest(self):
        s=b.genesis('physical')['natural']; s['cells']=b.initial_cells(True); initial=b.copy(s)
        for i in range(8):
            s,r,_=b.physical_step(s,i*DT,(i+1)*DT,i)
            self.assertEqual((r['water_residual_ng'],r['solid_residual_ng']),(0,0))
        for x,y in zip(initial['cells'],s['cells']):
            self.assertEqual(x['water_ng'],y['water_ng']); self.assertEqual(x['pore_ng'],y['pore_ng']); self.assertEqual(x['active'],y['active']); self.assertEqual(x['substrate'],y['substrate']); self.assertEqual(y['susp_ng'],0)
            self.assertLess(max(map(abs,y['q'])),1e-10)

    def test_diagonal_cached_direct(self):
        a=b.genesis('physical')['natural']; z=b.copy(a); counts=[0,0]; gross={k:0 for k in 'EDBT'}; direction=set()
        for i in range(16):
            a,r,c=b.physical_step(a,i*DT,(i+1)*DT,i); z,q,d=b.physical_step(z,i*DT,(i+1)*DT,i,cached=False)
            self.assertEqual(a,z); self.assertEqual(r,q); self.assertLessEqual(r['max_projection_ng'],64); counts[0]+=c; counts[1]+=d
            for x in r['solid']:
                gross[x['kind']]+=x['amount_ng']
                if x['kind'] in 'BT' and x['amount_ng']: direction.add((x['kind'],x['axis']))
        self.assertEqual(b.totals(a['cells']),tuple(a['initial_totals_ng'])); self.assertEqual(direction,{(k,j) for k in 'BT' for j in (0,1)})
        self.assertTrue(all(v>0 for v in gross.values())); self.assertLess(counts[0],counts[1])

    def test_receipt_corruption_and_rollback(self):
        s=b.genesis('physical')['natural']; before=canonical(s); raw=b.worker(s['cells'],DT,0)['result']
        for change in [lambda r:r['F'].pop(),lambda r:r['F'][-1].update(id=r['F'][0]['id']),lambda r:r['rows'].pop(),lambda r:r['rows'].append(r['rows'][0]),lambda r:r['rows'][0].update(paid=1e6),lambda r:r['next'][0].update(h=r['next'][0]['h']+.01),lambda r:r['imp'][0].__setitem__(0,r['imp'][0][0]+1)]:
            x=copy.deepcopy(raw); change(x)
            with self.assertRaises(Rejected):b.project(s['cells'],x,0)
        with self.assertRaises(Rejected):b.physical_step(s,0,DT,0,inject=True)
        with self.assertRaises(Rejected):b.worker(s['cells'],100_000_000,0)
        self.assertEqual(canonical(s),before)

    def test_invalid_state_config(self):
        s=b.genesis('physical')
        for change in [lambda x:x['natural']['config'].update(frame='wrong'),lambda x:x['natural']['cells'][0].update(water_ng=-1),lambda x:x['natural']['cells'][0].update(pore_ng=10**15),lambda x:x['natural']['cells'][0].update(q=[float('inf'),0]),lambda x:x['natural']['cells'][0].update(susp_ng=1),lambda x:x['natural'].update(solver_tick=1)]:
            a=copy.deepcopy(s); change(a)
            with self.assertRaises(Rejected):b.verify(a,'physical')

    def test_durable_authority(self):
        path=self.root/'candidate.db'; w=b.World(path); opening=w.snapshot(); r=[]; pure=opening
        try:
            for i in range(4):
                p=b.command('physical',str(i),i,'step',to=(i+1)*DT); pure,expected=b.apply('coordinator',p,pure,'physical'); result=w.execute('coordinator',p,1)
                self.assertEqual(result,expected); self.assertEqual(w.execute('coordinator',p,1),result); r.append(result)
                self.assertEqual(w.snapshot(),pure)
            cp=w.checkpoint(); self.assertEqual(w.checkpoint(),cp); self.assertEqual(w.verify(),pure)
            for p,actor,g in [(b.command('physical','stale',0,'step',to=5*DT),'coordinator',1),(b.command('physical','bad',4,'step',to=5*DT),'alice',1),(b.command('physical','bad',4,'step',to=5*DT),'coordinator',2),(b.command('legacy','bad',4,'step',to=5*DT),'coordinator',1),(b.command('physical','0',4,'step',to=5*DT),'coordinator',1),(b.command('physical','bad',4,'step',to=4*DT),'coordinator',1),(b.command('physical','bad',4,'sea_level',level_mm=0),'coordinator',1)]:
                with self.assertRaises(Rejected):w.execute(actor,p,g)
            self.assertEqual(w.snapshot(),pure); self.assertEqual(w.db.execute('SELECT COUNT(*) FROM journal20').fetchone()[0],4); self.assertEqual(w.db.execute('SELECT COUNT(*) FROM outbox20').fetchone()[0],4)
        finally:w.close()
        w=b.World(path)
        try:self.assertEqual(w.verify(),pure); self.assertEqual(w.checkpoint(),cp)
        finally:w.close()
        with self.assertRaises(Rejected):b.World(path,'legacy')

    def test_foreign_schema(self):
        path=self.root/'old.db'; w=old.World(path,profile='natural'); s=w.snapshot(); w.close()
        with self.assertRaises(Rejected):b.World(path)
        w=old.World(path,profile='natural')
        try:self.assertEqual(w.verify(),s)
        finally:w.close()

    def test_process_interruptions(self):
        path=self.root/'crash.db'; w=b.World(path); opening=w.snapshot(); w.close()
        code="from src import m1_authority_bridge as b; import sys; w=b.World(sys.argv[1]); w.execute('coordinator',b.command('physical','first',0,'step',to=2500000),1,_crash=sys.argv[2])"
        for mode,exit_code,version in [('before',81,0),('after',82,1)]:
            p=subprocess.run([sys.executable,'-c',code,str(path),mode],capture_output=True,text=True,timeout=30); self.assertEqual(p.returncode,exit_code,p.stderr)
            w=b.World(path)
            try:
                self.assertEqual(w.verify()['version'],version); self.assertEqual(w.db.execute('SELECT COUNT(*) FROM outbox20').fetchone()[0],version)
                if not version:self.assertEqual(w.snapshot(),opening)
                else:
                    a,r=b.apply('coordinator',b.command('physical','first',0,'step',to=DT),opening,'physical'); self.assertEqual(w.snapshot(),a); self.assertEqual(w.execute('coordinator',b.command('physical','first',0,'step',to=DT),1),r)
            finally:w.close()

    def test_tampered_journal_outbox_state(self):
        for table,col in [('journal20','receipt'),('outbox20','receipt'),('state20','state'),('checkpoint20','hash')]:
            path=self.root/(table+'.db'); w=b.World(path)
            w.execute('coordinator',b.command('physical','x',0,'step',to=DT),1); w.checkpoint(); w.db.execute(f"UPDATE {table} SET {col}='corrupted'"); w.close()
            with self.assertRaises(Rejected):b.World(path)


if __name__=='__main__':unittest.main()
