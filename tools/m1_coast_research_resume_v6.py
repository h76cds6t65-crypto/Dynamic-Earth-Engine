"""Research-only continuation of externally pinned executed DBs, NOT physical replay."""
import hashlib,json,sqlite3,sys,time,zipfile,shutil,os
from pathlib import Path,PurePosixPath
from src import m1_coast_durable as d
from src.m0 import canonical,digest
from m1_coast_transport import Transport
ZIP='61aa615de79978b18aa770eda4eefd1559df32f71c68e9968859a59b7323c3b1'
PINS={1:('b42f91304353cd2a2d3a900436074668b61a0bfd110b2c88c13e5f7c30537264',600000000,330000000),2:('c216a5c105c5dea3422b89f0d8f18c327ca2756c9167d449df107e31a6720f01',350000000,150000000),4:('a6b6212cc2f1157e83ed3348f7900a59808595f279de06ea449768c643d53aa2',220000000,170000000)}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def source_pins():
    d.check_sources()
    for name,pin in [(d.__file__,'59a7565310025871ba25845117e8cf1558ad86ca'),(sys.modules['m1_coast_transport'].__file__,'e2ec63ff4d90c010b7ec2ffb4000d0edd019b04b')]:
        need(blob(Path(name).read_bytes())==pin,'source pin')
def restore(archive,dst):
    need(not dst.exists() and not dst.is_symlink(),'destination exists')
    need(sha(archive.read_bytes())==ZIP,'archive pin')
    with zipfile.ZipFile(archive) as z:
        m=json.loads(z.read('SHA256_MANIFEST.json'));need(len(m)==16 and len(z.namelist())==17 and set(z.namelist())==set(m)|{'SHA256_MANIFEST.json'},'archive inventory')
        for name,h in m.items():
            p=PurePosixPath(name);need(not p.is_absolute() and p.as_posix()==name and '..' not in p.parts and sha(z.read(name))==h,'archive payload')
        dst.mkdir()
        for f,(h,t,_) in PINS.items():
            raw=z.read(f'run/f{f}.sqlite');need(sha(raw)==h,'DB pin');(dst/f'f{f}.sqlite').write_bytes(raw)
        return len(m)
def inspect(db,f):
    need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'SQLite integrity')
    raw,chain,ident=db.execute('SELECT state,chain,identity FROM state21').fetchone();s=json.loads(raw);d.verify(s,f);need(raw==canonical(s) and ident==canonical(d.identity(f)),'identity/encoding')
    prev=d.ZERO;count=0;clock=0;steps=0;export=0
    for v,a,k,p,r,h in db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version'):
        cmd=json.loads(p);rec=json.loads(r);count+=1;d.validate(a,cmd,f)
        need((v,k,p,r)==(count,cmd['key'],canonical(cmd),canonical(rec)) and cmd['expected_version']==v-1,'journal identity')
        need(rec['version']==v and rec['payload_hash']==digest(cmd) and rec['actor']==a and rec['key']==k,'receipt identity')
        need(db.execute('SELECT receipt FROM outbox21 WHERE version=?',(v,)).fetchone()==(r,),'outbox')
        prev=digest([prev,a,cmd,rec]);need(prev==h,'chain')
        for e in rec['effects']:
            q=e['receipt']
            if e.get('kind')=='sea_level':export+=sum(x['solid_out_ng'] for x in q['rows'])
            else:
                need(e['start']==clock and e['end']>clock,'clock');clock=e['end'];steps+=1;export+=sum(x['solid_out_ng'] for x in q['coast']['rows'])
        need(rec['tick']==clock,'receipt clock')
    need(count==s['version'] and prev==chain and clock==s['tick'] and export==s['coast']['solid_out'] and rec['state_hash']==digest(s),'head')
    need(db.execute('SELECT COUNT(*) FROM outbox21').fetchone()==(count,) and not db.execute('SELECT 1 FROM checkpoint21').fetchone(),'inventory')
    return s,chain,steps

def run(f,src,dst,seconds,max_commands=100):
    source_pins();pin,tick,replayed=PINS[f];need(type(max_commands) is int and 1<=max_commands<=100 and 0<seconds<=120,'budget')
    need(not dst.exists() and not dst.is_symlink(),'destination exists');need(sha(src.read_bytes())==pin,'DB pin')
    need(not any(Path(str(src)+s).exists() for s in ('-wal','-shm','-journal')),'source sidecar')
    with src.open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b)
    need(sha(dst.read_bytes())==pin,'copy pin');start=time.monotonic();opening=[]
    class ResearchOpening(d.World):
        first=True
        def verify(self):
            if not self.first:return super().verify()
            with d.tx(self.db):
                s,h,n=inspect(self.db,f);need(s['tick']==tick,'opening clock');opening.append((digest(s),h,n))
            self.first=False;return s
    failure=None;new=[]
    with Transport():
        w=ResearchOpening(dst,f)
        try:
            open_seconds=time.monotonic()-start;print('OPEN',f,tick,open_seconds,flush=True)
            for _ in range(max_commands):
                if time.monotonic()-start>=seconds:break
                s=w.snapshot();end=min(s['tick']+10000000,1000000000)
                if end==s['tick']:break
                before=(digest(s),w.row()[1]);cmd=d.command(f,f'step-{end}',s['version'],'step',to=end)
                try:r=w.execute('coordinator',cmd,1)
                except Exception as e:
                    failure=dict(type=type(e).__name__,message=str(e),unchanged=before==(digest(w.snapshot()),w.row()[1]));break
                s=w.snapshot();x=s['coast'];ww,mm=d.b.totals(x['cells']);row=dict(tick=s['tick'],version=s['version'],state_hash=digest(s),chain=w.row()[1],receipt_hash=digest(r),water_residual_ng=ww-x['initial'][0]-x['rain']-x['sea_in']+x['sea_out'],solid_residual_ng=mm+x['solid_out']-x['initial'][1],steps=len(r['effects']),retries=sum(len(e['rejected_ns']) for e in r['effects']),solid_out_ng=x['solid_out']);new.append(row)
                tmp=dst.with_suffix('.progress.tmp');tmp.write_text(json.dumps(new,sort_keys=True,indent=2)+'\n');tmp.replace(dst.with_suffix('.progress.json'));print('NEW',f,end,flush=True)
            with d.tx(w.db):s,h,n=inspect(w.db,f)
        finally:w.close()
    result=dict(factor=f,status='REJECTED' if failure else 'COMPLETE_EXECUTION_ONLY' if s['tick']==1000000000 else 'TIME_BUDGET_INCOMPLETE',opening_scope='pinned previously executed DB, structural checks only',opening_tick=tick,verified_physics_prefix_ns=replayed,opening_state=opening[0],opening_seconds=open_seconds,final_tick=s['tick'],state_hash=digest(s),chain=h,steps=n,new=new,failure=failure,db_sha256=sha(dst.read_bytes()),independent_full_physics_replay='NOT_RUN',seconds=time.monotonic()-start)
    dst.with_suffix('.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');return result
if __name__=='__main__':
    if sys.argv[1]=='restore':raise ValueError('Use pinned v4 plus staged v1 delta restore')
    else:print(json.dumps(run(int(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),float(sys.argv[4])),sort_keys=True))
