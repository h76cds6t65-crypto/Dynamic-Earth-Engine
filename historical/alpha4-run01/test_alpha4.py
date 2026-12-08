import copy
import pathlib
import subprocess
import sys
import tempfile
import unittest
from src.m0_v4 import World, Inbox, command, movement, recover_copy, REGISTRY, FRAME
from src.m0 import Rejected, digest
from src.coupling import proposal, flow, read, write, available, NS, MAX_INTERVAL


def transfer(pid='water', kind='water', source='A', destination='B', rate=10, a=70000, b=30000, after=(), extra=()):
    r=REGISTRY[kind]
    return proposal(pid,r['owner'],[read(kind,source,a),read(kind,destination,b),*extra],
                    [write(kind,source),write(kind,destination)],
                    flow(kind,r['owner'],r['unit'],FRAME,source,destination,rate),after)


def boundary(pid,mode,account,stock,rate=10,after=(),kind='water'):
    r=REGISTRY[kind]
    return proposal(pid,r['owner'],[read(kind,account,stock)],[write(kind,account)],
                    flow(kind,r['owner'],r['unit'],FRAME,account if mode=='output' else '',account if mode=='input' else '',rate,mode),after)


class Coupling(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'world.db'; self.w=World(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def op(self,actor,key,op,**args):
        s=self.w.snapshot(); return self.w.execute(actor,command(key,s['version'],op,**args),s['generation'])
    def step(self,proposals,end=NS,key='coupled'):
        return self.op('coordinator',key,'couple',to=end,proposals=proposals)
    def schedule(self,key,amount, due=NS, reserve=True, priority=0):
        return self.op('alice',key,'schedule',event_id=key,due=due,priority=priority,move=movement(amount=amount),reserve=reserve)['effects'][0]['event_id']
    def rejected(self,fn,reason=None):
        before=self.w.verify(); counts=[self.w.db.execute('SELECT COUNT(*) FROM '+t).fetchone() for t in ('journal4','outbox4','checkpoint4')]
        with self.assertRaises(Rejected) as cm: fn()
        if reason: self.assertIn(reason,str(cm.exception))
        self.assertEqual(self.w.verify(),before)
        self.assertEqual([self.w.db.execute('SELECT COUNT(*) FROM '+t).fetchone() for t in ('journal4','outbox4','checkpoint4')],counts)
    def test_exact_flux_and_time(self):
        r=self.step([transfer()],end=2*NS); s=self.w.verify()
        self.assertEqual(s['stock']['water'],{'A':69980,'B':30020}); self.assertEqual(s['tick'],2*NS)
        self.assertEqual(r['effects'][0]['delta'],{'A':-20,'B':20}); self.assertEqual(s['boundary']['water'],{'in':0,'out':0})
    def test_boundary_explicit_source_sink(self):
        self.step([boundary('rain','input','A',70000,30),boundary('export','output','B',30000,8)])
        s=self.w.verify(); self.assertEqual(s['stock']['water'],{'A':70030,'B':29992}); self.assertEqual(s['boundary']['water'],{'in':30,'out':8}); self.assertEqual(sum(s['stock']['water'].values()),100022)
    def test_owner_dependency_and_staged_reads(self):
        w=transfer('water',rate=15); g=transfer('grain','grain',rate=4,a=12000,b=8000,after=['water'],extra=[read('water','B',30015)])
        r=self.step([g,w]); self.assertEqual([x['proposal_id'] for x in r['effects']],['water','grain']); self.assertEqual(self.w.verify()['stock']['grain'],{'A':11996,'B':8004})
    def test_bad_staged_read_rollback_all(self):
        self.rejected(lambda:self.step([transfer('water'),transfer('grain','grain',a=12000,b=8000,after=['water'],extra=[read('water','B',30000)])]),'staged read')
    def test_read_write_conflict(self):
        self.rejected(lambda:self.step([transfer('water'),transfer('grain','grain',a=12000,b=8000,extra=[read('water','B',30000)])]),'unordered')
    def test_write_write_conflict(self):
        self.rejected(lambda:self.step([transfer('p'),transfer('q')]),'unordered')
    def test_transitive_dependency(self):
        p=transfer('p',rate=10); q=transfer('q','grain',a=12000,b=8000,after=['p']); r=transfer('r',rate=5,a=69990,b=30010,after=['q'])
        self.assertEqual([x['proposal_id'] for x in self.step([r,q,p])['effects']],['p','q','r']); self.assertEqual(self.w.verify()['stock']['water']['A'],69985)
    def test_cycle_unknown_duplicate(self):
        for ps in ([transfer('p',after=['q']),transfer('q',after=['p'])],[transfer('p',after=['absent'])],[transfer('p'),transfer('p')],[transfer('p',after=['p'])]):
            with self.subTest(ps=ps): self.rejected(lambda:self.step(ps))
    def test_owner_unit_frame_and_boundary_rejections(self):
        for key,bad in [('owner','CIV'),('unit','kg'),('frame','other'),('boundary','unknown')]:
            p=transfer(); (p if key=='owner' else p['flow'])[key]=bad
            with self.subTest(key=key): self.rejected(lambda:self.step([p]))
    def test_read_write_set_rejections(self):
        for mutate in (lambda p:p['writes'].pop(),lambda p:p['reads'].pop(),lambda p:p['reads'].append(p['reads'][0]),lambda p:p['writes'].append(p['writes'][0])):
            p=transfer(); mutate(p); self.rejected(lambda:self.step([p]))
    def test_fraction_budget_and_noncoordinator(self):
        self.rejected(lambda:self.step([transfer(rate=1)],end=NS//2),'fractional')
        self.rejected(lambda:self.step([transfer()],end=MAX_INTERVAL+1))
        self.rejected(lambda:self.step([]))
        self.rejected(lambda:self.op('alice','bad','couple',to=NS,proposals=[transfer()]),'coordinator')
    def test_reservation_and_cancel(self):
        eid=self.schedule('reserved',69999,due=2*NS); s=self.w.verify(); self.assertEqual(available(s,'water','A'),1); self.assertEqual(s['stock']['water']['A'],70000)
        self.rejected(lambda:self.schedule('over',2,due=2*NS),'unreserved')
        self.rejected(lambda:self.step([transfer(rate=2)]),'unreserved')
        self.op('alice','cancel','cancel',event_id=eid); self.step([transfer(rate=2)]); self.assertEqual(self.w.verify()['stock']['water']['A'],69998)
    def test_reservation_blocks_unreserved_event(self):
        self.schedule('locked',69999,priority=1); self.schedule('unlocked',2,reserve=False,priority=0)
        r=self.op('coordinator','go','advance',to=NS); self.assertEqual([x['status'] for x in r['effects']],['FAILED','APPLIED']); s=self.w.verify(); self.assertEqual(s['stock']['water']['A'],1); self.assertFalse(s['pending'])
    def test_reservation_revocation_releases(self):
        self.schedule('locked',70000); self.op('admin','revoke','permission',subject='alice',kind='water',allow=False)
        r=self.op('coordinator','go','advance',to=NS); self.assertEqual(r['effects'][0]['status'],'FAILED'); self.assertEqual(available(self.w.verify(),'water','A'),70000)
    def test_flux_event_boundary(self):
        self.schedule('event',5,due=NS)
        self.rejected(lambda:self.step([transfer()],end=2*NS),'split at event')
        r=self.step([transfer()]); self.assertEqual([x['status'] for x in r['effects']],['APPLIED','APPLIED']); self.assertEqual(self.w.verify()['stock']['water']['A'],69985)
    def test_insufficient_output_does_not_commit_source(self):
        ps=[boundary('rain','input','B',30000,10),boundary('loss','output','A',70000,70001)]
        # Lexicographic ordering must execute the valid credit first to exercise rollback.
        ps[0]['id']='a'; ps[1]['id']='z'; self.rejected(lambda:self.step(ps),'unreserved')
    def test_idempotency_and_lease(self):
        p=command('once',0,'couple',to=NS,proposals=[transfer()]); r=self.w.execute('coordinator',p,1); self.assertEqual(self.w.execute('coordinator',p,1),r)
        q=copy.deepcopy(p); q['args']['proposals'][0]['flow']['rate']=11; self.rejected(lambda:self.w.execute('coordinator',q,1),'conflict')
        self.op('admin','rotate','rotate'); self.rejected(lambda:self.w.execute('coordinator',p,1),'lease')
    def test_reopen_checkpoint_recovery(self):
        self.schedule('future',5,due=2*NS); self.step([boundary('rain','input','B',30000,10)]); h=self.w.checkpoint(); before=self.w.verify(); self.w.close(); self.w=World(self.path)
        self.assertEqual(self.w.checkpoint(),h); self.assertEqual(self.w.verify(),before)
        self.w.db.execute("UPDATE state4 SET state='{}'"); original=self.path.read_bytes(); dst=self.path.with_name('recovered.db')
        self.assertEqual(recover_copy(self.path,dst),before); self.assertEqual(original,self.path.read_bytes()); w=World(dst)
        try: self.assertEqual(w.verify(),before); self.assertEqual(w.checkpoint(),h)
        finally:w.close()
    def test_two_connections_and_schema(self):
        other=World(self.path)
        try:
            self.step([transfer()]); self.rejected(lambda:other.execute('coordinator',command('stale',0,'couple',to=NS,proposals=[transfer()]),1),'version')
        finally:other.close()
        from src.m0_v3 import World as Old
        p=self.path.with_name('old.db'); old=Old(p); old.close(); before=p.read_bytes()
        with self.assertRaises(Rejected): World(p)
        self.assertEqual(p.read_bytes(),before)
    def test_independent_determinism(self):
        other=World(self.path.with_name('other.db'))
        try:
            ps=[transfer('w'),transfer('g','grain',a=12000,b=8000)]; cmd=command('go',0,'couple',to=NS,proposals=ps)
            self.assertEqual(self.w.execute('coordinator',cmd,1),other.execute('coordinator',cmd,1)); self.assertEqual(self.w.checkpoint(),other.checkpoint())
        finally:other.close()
    def test_crash_before_after_coupled_commit(self):
        for phase,code in [('before',81),('after',82)]:
            before=self.w.verify(); self.w.close()
            body='from src.m0_v4 import *; from tests.test_alpha4 import transfer, NS; import sys; w=World(sys.argv[1]); w.execute("coordinator",command("crash",0,"couple",to=NS,proposals=[transfer()]),1,_crash=sys.argv[2])'
            # tests is a namespace package locally; add tests directory explicitly to avoid an installed package shadow.
            body=body.replace('from tests.test_alpha4 import','from test_alpha4 import')
            body='import sys; sys.path.insert(0,"tests"); '+body
            try: r=subprocess.run([sys.executable,'-c',body,str(self.path),phase],capture_output=True,timeout=15)
            finally:self.w=World(self.path)
            self.assertEqual(r.returncode,code,r.stderr)
            if phase=='before':self.assertEqual(self.w.verify(),before)
            else:
                self.assertEqual(self.w.verify()['stock']['water']['A'],69990)
                self.assertEqual(self.w.execute('coordinator',command('crash',0,'couple',to=NS,proposals=[transfer()]),1)['version'],1)
    def test_coupled_outbox_and_projection(self):
        self.step([transfer()]); before=self.w.verify(); inbox=Inbox(self.path.with_name('inbox.db'))
        try:self.assertEqual(self.w.deliver(inbox),1); self.assertEqual(self.w.deliver(inbox),0); self.assertEqual(inbox.count(),1)
        finally:inbox.close()
        t,p,v=self.w.project(FRAME,'root',(10,0,0),(2,0,0)); self.assertEqual(t,NS); self.assertEqual(p,(10**29+10,0,0)); self.assertEqual(self.w.verify(),before)

if __name__=='__main__': unittest.main()
