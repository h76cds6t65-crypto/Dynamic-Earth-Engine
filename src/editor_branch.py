"""Bounded local intervention ledger; owner semantics delegated to schema19.
Trusted host only. Distinct experimental file format, never a schema19 world.
"""
import json
import os
import pathlib
import sqlite3
import tempfile
import uuid
from src import m0_v19 as rt
from src.m0 import canonical, digest, Rejected
from src.m0_v2 import connect, tx

PREFIX_LIMIT = 256
BRANCH_LIMIT = 128

def need(condition, message='invalid editor request'):
    if not condition:
        raise Rejected(message)

def parse(raw):
    obj = json.loads(raw)
    need(canonical(obj) == raw, 'noncanonical data')
    return obj

def prefix_state(meta, prefix):
    need(set(meta)=={'format','branch','parent','fork_version','fork_tick','parent_chain','anchor_hash','prefix_hash'}, 'metadata fields')
    need(meta['format']=='editor-branch-1' and type(meta['branch']) is str and len(meta['branch'])==32 and all(c in '0123456789abcdef' for c in meta['branch']), 'branch identity')
    profile=meta['parent']['profile']
    need(meta['parent']==rt.identity(profile), 'parent identity')
    need(type(meta['fork_version']) is int and 0<=meta['fork_version']<=PREFIX_LIMIT and len(prefix)==meta['fork_version'], 'prefix bound')
    need(digest(prefix)==meta['prefix_hash'], 'prefix hash')
    state=rt.genesis(profile); chain=rt.ZERO
    for v,actor,key,p,r,h in prefix:
        state,expected=rt.apply(actor,p,state)
        chain=digest([chain,actor,p,expected])
        need(v==state['version'] and key==p['key'] and r==expected and h==chain, 'parent prefix mismatch')
    need(chain==meta['parent_chain'] and digest(state)==meta['anchor_hash'] and state['tick']==meta['fork_tick'], 'anchor mismatch')
    return state

def intent(meta,key,version,kind,value):
    return dict(branch=meta['branch'],key=key,expected_version=version,kind=kind,value=value)

def apply(meta,state,p):
    need(type(p) is dict and set(p)=={'branch','key','expected_version','kind','value'})
    need(p['branch']==meta['branch'] and type(p['key']) is str and 0<len(p['key'])<=64 and type(p['expected_version']) is int and p['expected_version']==state['version'])
    need(type(p['kind']) is str and type(p['value']) is int)
    if p['kind']=='sea_level':
        args={'level_mm':p['value']}
    elif p['kind']=='step':
        args={'to':p['value']}
    else: raise Rejected('unsupported intervention')
    command=rt.command('editor:'+meta['branch']+':'+p['key'],state['version'],p['kind'],profile=state['profile'],**args)
    after,owner=rt.apply('coordinator',command,state)
    receipt=dict(branch=meta['branch'],key=p['key'],kind=p['kind'],version=after['version'],tick=after['tick'],before_hash=digest(state),after_hash=digest(after),owner_receipt=owner,provenance='EDITOR_INTERVENTION' if p['kind']=='sea_level' else 'EDITED_BRANCH_EVOLUTION')
    if p['kind']=='sea_level':
        a,b=state['natural'],after['natural']
        ins=b['sea_in_ng']-a['sea_in_ng']; outs=b['sea_out_ng']-a['sea_out_ng']; solid=b['sediment_out_ng']-a['sediment_out_ng']
        need(min(ins,outs,solid)>=0 and sum(b['water_ng'].values())-sum(a['water_ng'].values())==ins-outs,'water source/sink')
        stock=lambda x:sum(x['bed_solid_ng'].values())+sum(x['suspended_ng'].values())
        need(stock(b)-stock(a)==-solid,'solid source/sink')
        receipt['source_sink']={'source':'prescribed_external_ocean','water_in_ng':ins,'water_out_ng':outs,'solid_out_ng':solid,'old_level_mm':a['sea_level_mm'],'new_level_mm':b['sea_level_mm']}
    return after,receipt

class Branch:
    def __init__(self,path):
        path=pathlib.Path(path).resolve(strict=True)
        self.db=connect(path)
        try:
            tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            need(tables=={"branch","edits"},"foreign branch schema")
            self.verify()
        except BaseException: self.db.close(); raise
    def close(self): self.db.close()
    def _read(self):
        row=self.db.execute('SELECT meta,prefix,state,chain FROM branch WHERE id=1').fetchone()
        need(row is not None,'missing branch')
        meta,prefix,state=map(parse,row[:3])
        return meta,prefix,state,row[3]
    def _verify(self):
        meta,prefix,stored,h=self._read();state=prefix_state(meta,prefix);chain=digest(meta)
        rows=self.db.execute('SELECT seq,key,payload,receipt,chain FROM edits ORDER BY seq').fetchall()
        need(len(rows)<=BRANCH_LIMIT,'branch bound')
        for i,(seq,key,p,r,c) in enumerate(rows,1):
            p,r=parse(p),parse(r);state,expected=apply(meta,state,p);chain=digest([chain,p,expected])
            need(seq==i and key==p['key'] and r==expected and c==chain,'edit replay mismatch')
        need(state==stored and h==chain,'branch state mismatch')
        return meta,state,chain,len(rows)
    def verify(self):
        with tx(self.db): return self._verify()[1]
    def metadata(self):
        with tx(self.db): return self._read()[0]
    def snapshot(self):
        with tx(self.db): return self._read()[2]
    def preview(self,p):
        with tx(self.db):
            meta,state,_,count=self._verify();need(count<BRANCH_LIMIT,'branch bound')
            return apply(meta,state,p)[1]
    def preview_many(self,proposals):
        """Independent alternatives against one verified snapshot; not a batch commit."""
        need(type(proposals) is list and 0<len(proposals)<=16, "preview batch bound")
        with tx(self.db):
            meta,state,_,count=self._verify();need(count<BRANCH_LIMIT,"branch bound")
            return [apply(meta,state,p)[1] for p in proposals]
    def commit(self,p):
        with tx(self.db):
            meta,state,h,count=self._verify()
            need(type(p) is dict and type(p.get('key')) is str)
            old=self.db.execute('SELECT payload,receipt FROM edits WHERE key=?',(p['key'],)).fetchone()
            if old:
                need(old[0]==canonical(p),'idempotency conflict');return parse(old[1])
            need(count<BRANCH_LIMIT,'branch bound');after,r=apply(meta,state,p);chain=digest([h,p,r])
            self.db.execute('INSERT INTO edits VALUES(?,?,?,?,?)',(count+1,p['key'],canonical(p),canonical(r),chain))
            self.db.execute('UPDATE branch SET state=?,chain=? WHERE id=1',(canonical(after),chain))
            return r

def fork(parent,destination,version):
    need(type(parent) is rt.World and type(version) is int and 0<=version<=PREFIX_LIMIT,'fork bound')
    dst=pathlib.Path(destination).absolute()
    if dst.exists() or dst.is_symlink(): raise FileExistsError(dst)
    # Parent verification and history extraction share one consistent transaction.
    with tx(parent.db):
        final,chain=rt.replay(parent.db,parent.profile);raw,h,_=parent._row()
        need(raw==canonical(final) and h==chain and version<=final['version'],'parent state/version')
        prefix=[[v,a,k,parse(p),parse(r),c] for v,a,k,p,r,c in parent.db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal19 WHERE version<=? ORDER BY version',(version,))]
    state=rt.genesis(parent.profile)
    for _,a,_,p,_,_ in prefix: state,_=rt.apply(a,p,state)
    meta=dict(format='editor-branch-1',branch=uuid.uuid4().hex,parent=rt.identity(parent.profile),fork_version=version,fork_tick=state['tick'],parent_chain=prefix[-1][-1] if prefix else rt.ZERO,anchor_hash=digest(state),prefix_hash=digest(prefix))
    prefix_state(meta,prefix)
    fd,tmp=tempfile.mkstemp(prefix='.editor-',dir=dst.parent);os.close(fd)
    try:
        db=connect(tmp)
        try:
            with tx(db):
                db.execute('CREATE TABLE branch(id INTEGER PRIMARY KEY CHECK(id=1),meta TEXT NOT NULL,prefix TEXT NOT NULL,state TEXT NOT NULL,chain TEXT NOT NULL)')
                db.execute('CREATE TABLE edits(seq INTEGER PRIMARY KEY,key TEXT UNIQUE NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL)')
                db.execute('INSERT INTO branch VALUES(1,?,?,?,?)',(canonical(meta),canonical(prefix),canonical(state),digest(meta)))
        finally: db.close()
        b=Branch(tmp);b.close();os.link(tmp,dst)
    finally: pathlib.Path(tmp).unlink(missing_ok=True)
    return Branch(dst)
