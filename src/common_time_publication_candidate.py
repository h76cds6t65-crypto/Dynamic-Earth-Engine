"""M223 isolated single-coordinator roll-forward, not global atomic commit."""
import json, os
from src.m0 import canonical, digest, Rejected
from src.m0_v2 import connect, tx
from src.natural import need
from src.physical_durable_candidate import clock

class Coordinator:
    def __init__(self, path, worlds, plan):
        self.worlds=worlds
        need(type(worlds) is dict and len(worlds)>=2 and all(type(k) is str and k for k in worlds), 'roster')
        self.names=sorted(worlds)
        need(len({w.identity for w in worlds.values()})==len(worlds),'unique domain identity')
        paths=[os.path.realpath(w.db.execute('PRAGMA database_list').fetchone()[2]) for w in worlds.values()]
        need(len(set(paths))==len(paths),'unique native database')
        need(type(plan) is list and bool(plan),'plan')
        self.plan=json.loads(canonical(plan))
        # Full external plan preflight, no native mutation. Unknown is not a zero-rate shortcut.
        states={k:json.loads(worlds[k].genesis) for k in self.names}
        need(len({clock(s)[1] for s in states.values()})==1,'genesis clock')
        self.expected=[]
        keys={k:set() for k in self.names}
        for i,row in enumerate(self.plan):
            need(type(row) is dict and set(row)==set(self.names),'complete known activity roster')
            receipts={}
            for k in self.names:
                cmd=row[k];need(type(cmd) is dict and cmd.get('kind')=='water','known water command required')
                states[k],r,_=worlds[k]._advance(states[k],i,0,cmd)
                need(cmd['id'] not in keys[k],'duplicate native command id');keys[k].add(cmd['id'])
                receipts[k]=r
            times={(json.loads(r)['start_tick'],json.loads(r)['end_tick']) for r in receipts.values()}
            need(len(times)==1,'common time mismatch')
            self.expected.append(receipts)
        self.pin=digest(['m223',[[k,worlds[k].identity] for k in self.names],self.plan])
        self.db=connect(path)
        try:
            with tx(self.db):
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                need(not tables or tables=={'meta','barrier'},'coordinator schema')
                if not tables:
                    self.db.execute('CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1),pin TEXT NOT NULL)')
                    self.db.execute('CREATE TABLE barrier(seq INTEGER PRIMARY KEY,intent TEXT NOT NULL,published TEXT)')
                    self.db.execute('INSERT INTO meta VALUES(1,?)',(self.pin,))
                self.audit()
        except BaseException:
            self.db.close();raise
    def close(self):self.db.close()
    def audit(self, *, batched=False):
        need(self.db.execute('SELECT * FROM meta').fetchall()==[(1,self.pin)],'external plan pin')
        rows=self.db.execute('SELECT * FROM barrier ORDER BY seq').fetchall()
        need(len(rows)<=len(self.plan),'barrier length')
        complete=0
        for i,(seq,intent,published) in enumerate(rows):
            need(seq==i+1 and intent==canonical(self.plan[i]),'intent mismatch')
            if published is None:need(i==len(rows)-1,'pending not last')
            else:
                need(published==canonical(self.expected[i]),'publication mismatch');complete+=1
        # Native full replay always required, both reconciliation paths use identical receipts.
        counts={}
        for k in self.names:
            w=self.worlds[k];w.verify();n=w._head()[2];counts[k]=n
            need(complete<=n<=len(rows),'native head outside intent')
            if batched:
                actual=w.db.execute('SELECT seq,payload,receipt FROM journal ORDER BY seq').fetchall()
            else:
                actual=[w.db.execute('SELECT seq,payload,receipt FROM journal WHERE seq=?',(i+1,)).fetchone() for i in range(n)]
            expected=[(i+1,canonical(self.plan[i][k]),self.expected[i][k]) for i in range(n)]
            need(actual==expected,'native receipt/intent mismatch')
        # Published snapshot is only from coordinator rows, never current local heads.
        return dict(published=complete, pending=len(rows)>complete, counts=counts, ledger=[json.loads(r[2]) for r in rows[:complete]])
    def advance(self, *, crash=None):
        need(crash in (None,'intent','first','all','publish'),'crash hook')
        before=self.audit();i=before['published']
        if i==len(self.plan):return before
        if not before['pending']:
            with tx(self.db):self.db.execute('INSERT INTO barrier VALUES(?,?,NULL)',(i+1,canonical(self.plan[i])))
        if crash=='intent':os._exit(81)
        for j,k in enumerate(self.names):
            # Native exact retry is safe, even for already committed members.
            r=self.worlds[k].execute(self.plan[i][k]);need(r==self.expected[i][k],'native receipt')
            if j==0 and crash=='first':os._exit(82)
        if crash=='all':os._exit(83)
        pending=self.audit();need(pending['pending'] and all(n==i+1 for n in pending['counts'].values()),'incomplete barrier')
        with tx(self.db):self.db.execute('UPDATE barrier SET published=? WHERE seq=?',(canonical(self.expected[i]),i+1))
        if crash=='publish':os._exit(84)
        return self.audit()
