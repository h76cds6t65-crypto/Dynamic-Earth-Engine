"""M232 isolated external request contract, exclusive single coordinator writer."""
import os
from src.m0 import canonical, digest
from src.m0_v2 import connect, tx
from src.natural import need

class AdvanceRequests:
    def __init__(self, path, coordinator):
        self.c = coordinator
        self.pin = digest(['m232', coordinator.pin])
        self.db = connect(path)
        try:
            with tx(self.db):
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                need(not tables or tables=={'meta','request'},'request schema')
                if not tables:
                    self.db.execute('CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1),pin TEXT NOT NULL)')
                    self.db.execute('CREATE TABLE request(seq INTEGER PRIMARY KEY,rid TEXT UNIQUE NOT NULL)')
                    self.db.execute('INSERT INTO meta VALUES(1,?)',(self.pin,))
                self.audit()
        except BaseException:
            self.db.close();raise
    def close(self):self.db.close()
    def audit(self):
        need(self.db.execute('SELECT * FROM meta').fetchall()==[(1,self.pin)],'request plan pin')
        rows=self.db.execute('SELECT seq,rid FROM request ORDER BY seq').fetchall()
        a=self.c.audit(); p=a['published']
        need(p<=len(rows)<=min(p+1,len(self.c.plan)),'request/publication mismatch')
        need(not a['pending'] or len(rows)==p+1,'pending without request')
        need(all(seq==i+1 and type(rid) is str and 0<len(rid)<=128 for i,(seq,rid) in enumerate(rows)),'request sequence')
        return a,rows
    def submit(self, rid, target, pin, *, indexed=False, crash=None):
        need(type(rid) is str and 0<len(rid)<=128,'request id')
        need(type(target) is int and 1<=target<=len(self.c.plan),'target sequence')
        need(pin==self.pin,'request plan pin')
        need(crash in (None,'request','intent','first','all','publish'),'crash hook')
        a,rows=self.audit()
        prior=(self.db.execute('SELECT seq FROM request WHERE rid=?',(rid,)).fetchone() if indexed else next(((seq,) for seq,key in rows if key==rid),None))
        if prior is not None:
            need(prior==(target,),'request id conflict')
        else:
            need(target==len(rows)+1 and target==a['published']+1,'target already owned or gap')
            with tx(self.db):self.db.execute('INSERT INTO request VALUES(?,?)',(target,rid))
        if target>a['published']:
            if crash=='request':os._exit(85)
            a=self.c.advance(crash=crash)
            need(a['published']==target,'unexpected publication')
        # Receipt binds only this barrier, so a retry after later barriers is identical.
        return canonical(dict(pin=self.pin,id=rid,seq=target,receipt=a['ledger'][target-1]))
