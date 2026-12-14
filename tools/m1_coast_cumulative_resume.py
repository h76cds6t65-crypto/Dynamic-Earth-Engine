"""One exact proof/DB opening for bounded research continuation; no generic trust."""
import hashlib,json,shutil,sys,time
from pathlib import Path
import m1_coast_replay_segments as m
from m1_coast_transport import Transport
from src import m1_coast_durable as d
from src.m0 import digest

PROOF='1d596e75f40c0a1a8eaf2f2488b1e9b89a3c9f6277c627da32da4d5f30a95026'
DB='aa939c47409c66d924dc9258c3b41acf0add0c4f97f21435f9b55d00aa32a106'


def run(target,proof,dst,max_commands,seconds):
    start=time.monotonic();m.need(type(max_commands) is int and 1<=max_commands<=10 and seconds>0,'budget')
    m.need(not dst.exists() and not dst.is_symlink(),'destination exists')
    d.check_sources()
    for name,pin in m.SOURCE_PINS.items():
        raw=Path(name).read_bytes();m.need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'source pin')
    m.need(m.sha(proof.read_bytes())==PROOF and m.sha(target.read_bytes())==DB,'proof/DB pin')
    p=json.loads(proof.read_text());m.need(p['target']==DB and len(p['trace'])==3,'proof scope')
    with target.open('rb') as src,dst.open('xb') as out:shutil.copyfileobj(src,out)
    m.need(m.sha(dst.read_bytes())==DB,'copy pin')
    class ExactOpening(d.World):
        opening=True
        def verify(self):
            if not self.opening:return super().verify()
            with d.tx(self.db):
                s,h,rows=m.inspect(self.db)
                m.need(s['version']==18 and s['tick']==160000000 and digest(s)==p['state_hash'] and h==p['chain'],'head mismatch')
                for item,row in zip(p['trace'],rows[15:]):
                    v,a,k,cmd,r,chain=row;receipt=json.loads(r)
                    m.need(item==dict(version=v,tick=receipt['tick'],state_hash=receipt['state_hash'],chain=chain,receipt_hash=digest(receipt),steps=len(receipt['effects'])),'proof trace mismatch')
            self.opening=False;return s
    result=[];failure=None
    with Transport():
        w=ExactOpening(dst,4)
        try:
            print('OPEN',w.snapshot()['tick'],flush=True)
            for _ in range(max_commands):
                if time.monotonic()-start>=seconds:break
                s=w.snapshot();end=min(s['tick']+10000000,1000000000)
                if end==s['tick']:break
                before=(digest(s),w.row()[1]);cmd=d.command(4,f'step-{end}',s['version'],'step',to=end)
                try:r=w.execute('coordinator',cmd,1)
                except Exception as e:
                    failure=dict(type=type(e).__name__,message=str(e),unchanged=before==(digest(w.snapshot()),w.row()[1]));break
                s=w.snapshot();c=s['coast'];ww,mm=d.b.totals(c['cells'])
                result.append(dict(tick=s['tick'],version=s['version'],state_hash=digest(s),chain=w.row()[1],receipt_hash=digest(r),water_residual_ng=ww-c['initial'][0]-c['rain']-c['sea_in']+c['sea_out'],solid_residual_ng=mm+c['solid_out']-c['initial'][1],solid_out_ng=c['solid_out'],steps=len(r['effects']),retries=sum(len(v['rejected_ns']) for v in r['effects'])))
                print('NEW',json.dumps(result[-1]),flush=True)
                temp=dst.with_suffix('.progress.tmp');temp.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');temp.replace(dst.with_suffix('.progress.json'))
            s=w.snapshot();h=w.row()[1]
        finally:w.close()
    return dict(status='REJECTED' if failure else 'INCOMPLETE_GATE',new=result,failure=failure,final_tick=s['tick'],state_hash=digest(s),chain=h,db_sha256=m.sha(dst.read_bytes()),seconds=time.monotonic()-start,final_extended_physics_replay='NOT_RUN')

if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:4]),int(sys.argv[4]),float(sys.argv[5])),sort_keys=True))
