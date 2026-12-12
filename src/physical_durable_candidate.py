"""M166 trusted local, finite physical receipts; no authoritative runtime."""
import json, os
from src.m0 import canonical, digest, Rejected
from src.m0_v2 import connect, tx
from src.aquifer_river_interface import Contact, step as water_step
from src.staged_biomass_candidate import step as bio_step
from src.local_domain_candidate import packet
from src.natural import need

TABLES={'head','journal','outbox','checkpoint'}

def clock(s):
    l=s['state']['land']; return l['version'],l['tick']

class World:
    def __init__(self,path,contact,genesis):
        need(type(contact) is Contact and type(genesis) is dict and set(genesis)=={'contact','state'},'genesis schema')
        need(canonical(genesis['contact'])==canonical(contact.identity),'genesis contact')
        packet(contact.runoff.land,genesis['state']['land'])
        self.contact=contact;self.genesis=canonical(genesis)
        self.identity=digest(['physical-durable-v1',contact.identity,self.genesis])
        self.db=connect(path)
        try:
            with tx(self.db):
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                need(not tables or tables==TABLES,'foreign schema')
                if not tables:
                    for sql in ('CREATE TABLE head(id INTEGER PRIMARY KEY CHECK(id=1),identity TEXT,state TEXT,pin TEXT,seq INTEGER,terminal INTEGER)', 'CREATE TABLE journal(seq INTEGER PRIMARY KEY,key TEXT UNIQUE,payload TEXT,receipt TEXT,pin TEXT)', 'CREATE TABLE outbox(seq INTEGER PRIMARY KEY REFERENCES journal(seq),receipt TEXT)', 'CREATE TABLE checkpoint(seq INTEGER PRIMARY KEY,pin TEXT)'):
                        self.db.execute(sql)
                    self.db.execute('INSERT INTO head VALUES(1,?,?,?,?,0)',(self.identity,self.genesis,digest(genesis),0))
                self._verify()
        except BaseException:
            self.db.close();raise
    def close(self):self.db.close()
    def _head(self):
        r=self.db.execute('SELECT identity,state,pin,seq,terminal FROM head WHERE id=1').fetchone()
        need(r is not None and r[0]==self.identity,'identity');return r[1:]
    def _command(self,cmd):
        need(type(cmd) is dict and set(cmd)=={'id','identity','seq','before','version','tick','kind','forcing'},'command schema')
        need(type(cmd['id']) is str and 0<len(cmd['id'])<=128 and cmd['identity']==self.identity,'command identity')
        need(all(type(cmd[k]) is int and cmd[k]>=0 for k in ('seq','version','tick')) and cmd['kind'] in ('water','biomass'),'command clock/kind')
        try:return canonical(cmd)
        except (TypeError,ValueError) as e:raise Rejected('command encoding') from e
    def _advance(self,s,seq,terminal,cmd):
        p=self._command(cmd);v,t=clock(s)
        need(not terminal,'terminal biomass state; reentry blocked')
        need((cmd['seq'],cmd['before'],cmd['version'],cmd['tick'])==(seq,digest(s),v,t),'stale state')
        r=(water_step if cmd['kind']=='water' else bio_step)(self.contact,s,cmd['forcing']);n=r['state'];nv,nt=clock(n)
        stages=r['stages'];count=6 if cmd['kind']=='water' else 8
        need(len(stages)==count and (stages[0][0],stages[0][2])==(t,v) and (stages[-1][1],stages[-1][3])==(nt,nv),'stage bounds')
        need(all(a[0]<a[1] and a[3]==a[2]+1 for a in stages) and all(a[1]==b[0] and a[3]==b[2] for a,b in zip(stages,stages[1:])),'stage chain')
        need(r['start_pin']==digest(s) and r['end_pin']==digest(n) and not any(r['residual'].values()),'native pins/residual')
        end=int(cmd['kind']=='biomass')
        receipt=canonical(dict(identity=self.identity,seq=seq+1,command_pin=digest(cmd),before=digest(s),after=digest(n),start_version=v,end_version=nv,start_tick=t,end_tick=nt,terminal=bool(end),native=r))
        return n,receipt,end
    def _verify(self):
        s=json.loads(self.genesis);seq=0;terminal=0;cps=dict(self.db.execute('SELECT * FROM checkpoint'))
        def check():
            if seq in cps:need(cps.pop(seq)==digest(s),'checkpoint')
        check()
        for q,k,p,r,h in self.db.execute('SELECT * FROM journal ORDER BY seq'):
            cmd=json.loads(p);n,rr,end=self._advance(s,seq,terminal,cmd)
            need((q,k,p,r,h)==(seq+1,cmd['id'],canonical(cmd),rr,digest(n)),'journal')
            s=n;seq=q;terminal=end;check()
        need(not cps and self._head()==(canonical(s),digest(s),seq,terminal),'head/checkpoint')
        need(list(self.db.execute('SELECT seq,receipt FROM journal ORDER BY seq'))==list(self.db.execute('SELECT * FROM outbox ORDER BY seq')),'outbox')
        return s
    def verify(self):
        with tx(self.db):return self._verify()
    def checkpoint(self):
        with tx(self.db):
            s=self._verify();seq=self._head()[2];p=digest(s);self.db.execute('INSERT OR IGNORE INTO checkpoint VALUES(?,?)',(seq,p));return p
    def execute(self,cmd,*,indexed=True,crash=None):
        need(crash in (None,'before','after'),'crash hook');p=self._command(cmd)
        with tx(self.db):
            if indexed: row=self.db.execute('SELECT payload,receipt FROM journal WHERE key=?',(cmd['id'],)).fetchone()
            else: row=next(((a,b) for k,a,b in self.db.execute('SELECT key,payload,receipt FROM journal ORDER BY seq') if k==cmd['id']),None)
            if row is not None:
                need(row[0]==p,'transaction conflict');return row[1]
            raw,h,q,terminal=self._head();s=json.loads(raw);need(digest(s)==h,'head pin')
            n,r,end=self._advance(s,q,terminal,cmd);pin=digest(n)
            self.db.execute('INSERT INTO journal VALUES(?,?,?,?,?)',(q+1,cmd['id'],p,r,pin))
            self.db.execute('INSERT INTO outbox VALUES(?,?)',(q+1,r))
            self.db.execute('UPDATE head SET state=?,pin=?,seq=?,terminal=? WHERE id=1',(canonical(n),pin,q+1,end))
            if crash=='before':os._exit(81)
        if crash=='after':os._exit(82)
        return r

def command(world,s,seq,key,kind,forcing):
    v,t=clock(s);return dict(id=key,identity=world.identity,seq=seq,before=digest(s),version=v,tick=t,kind=kind,forcing=forcing)
