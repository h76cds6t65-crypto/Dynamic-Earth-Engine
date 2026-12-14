"""Exact-pinned research opening only; original World remains unchanged."""
import hashlib,json,shutil,sys,time
from pathlib import Path
import m1_coast_replay_segments as m
from m1_coast_transport import Transport
from src import m1_coast_durable as d
from src.m0 import digest,canonical
CERT='98531ef40077b2e66b1d4cce5d1a15e7096aad495c01b0c909655f70a795a112'

def open_pinned(anchor,target,proof,destination):
    m.need(not destination.exists() and not destination.is_symlink(),'destination exists')
    m.need(m.sha(proof.read_bytes())==CERT,'external certificate pin')
    verified=m.run(anchor,target,proof,0)
    m.need(verified['status']=='SUFFIX_REPLAY_COMPLETE' and verified['tick']==130000000,'incomplete cumulative replay')
    cert=json.loads(proof.read_text());expected=cert['state'];chain=cert['chain']
    with target.open('rb') as src,destination.open('xb') as dst:shutil.copyfileobj(src,dst)
    m.need(m.sha(destination.read_bytes())==m.TARGET,'copy pin')
    class ExactOpening(d.World):
        # Restrict the alternate opening to this one pinned copy. Subsequent verify is original full replay.
        opening=True
        def verify(self):
            if not self.opening:return super().verify()
            with d.tx(self.db):
                state,h,_=m.inspect(self.db);m.need(state==expected and h==chain,'opening mismatch')
            self.opening=False;return state
    return ExactOpening(destination,4)

def run(anchor,target,proof,destination,commands,seconds):
    m.need(type(commands) is int and 1<=commands<=10,'command bound');start=time.monotonic();rows=[];failure=None
    with Transport() as t:
        w=open_pinned(anchor,target,proof,destination)
        try:
            for _ in range(commands):
                if time.monotonic()-start>=seconds:break
                s=w.snapshot();end=s['tick']+10_000_000;before=(digest(s),w.row()[1]);p=d.command(4,f'step-{end}',s['version'],'step',to=end)
                try:r=w.execute('coordinator',p,1)
                except Exception as e:
                    after=(digest(w.snapshot()),w.row()[1]);failure={'type':type(e).__name__,'message':str(e),'unchanged':before==after};break
                x=w.snapshot();ww,mm=d.b.totals(x['coast']['cells']);c=x['coast'];rows.append(dict(tick=x['tick'],version=x['version'],state_hash=digest(x),chain=w.row()[1],receipt_hash=digest(r),water_residual_ng=ww-c['initial'][0]-c['rain']-c['sea_in']+c['sea_out'],solid_residual_ng=mm+c['solid_out']-c['initial'][1],solid_out_ng=c['solid_out'],steps=len(r['effects']),retries=sum(len(v['rejected_ns']) for v in r['effects'])))
                print(json.dumps(rows[-1]),flush=True)
            with d.tx(w.db):s,h,_=m.inspect(w.db)
        finally:w.close()
    return dict(status='REJECTED' if failure else 'INCOMPLETE_GATE',rows=rows,failure=failure,final_tick=s['tick'],final_state_hash=digest(s),final_chain=h,db_sha256=m.sha(destination.read_bytes()),db_bytes=destination.stat().st_size,seconds=time.monotonic()-start,opening='exact pinned cumulative replay, not independent genesis replay',final_extended_physics_replay='NOT_RUN')
if __name__=='__main__':
    a,b,c,e=map(Path,sys.argv[1:5]);print(json.dumps(run(a,b,c,e,int(sys.argv[5]),float(sys.argv[6])),sort_keys=True))
