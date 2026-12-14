"""Pinned cumulative fine-grid verification and continuation; research only."""
import json, shutil, sys, time, zipfile
from pathlib import Path
import m1_coast_replay_segments as m
from m1_coast_transport import Transport
from src import m1_coast_durable as d
from src.m0 import canonical, digest

ZIP='5a138d22eb2e722aea2db9e9669bfcc938bad50f2ad0dda77d17d3627d16d8b5'
DB='aa939c47409c66d924dc9258c3b41acf0add0c4f97f21435f9b55d00aa32a106'
CERT='98531ef40077b2e66b1d4cce5d1a15e7096aad495c01b0c909655f70a795a112'


def restore(archive, root):
    m.need(m.sha(archive.read_bytes())==ZIP,'archive pin')
    m.need(not root.exists() and not root.is_symlink(),'destination exists')
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('SHA256_MANIFEST.json'))
        m.need(len(manifest)==29 and len(z.namelist())==30 and set(z.namelist())==set(manifest)|{'SHA256_MANIFEST.json'},'archive inventory')
        for name,h in manifest.items():
            p=Path(name);m.need(not p.is_absolute() and '..' not in p.parts and m.sha(z.read(name))==h,'archive payload '+name)
        root.mkdir()
        for name in manifest:
            dst=root/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(name))
    return manifest


def verify_suffix(old, root):
    anchor=root/'verified_prefix/f4_130ms.sqlite';proof=root/'f4_replay_certificate.json';target=root/'run/f4.sqlite'
    m.need(m.sha(proof.read_bytes())==CERT and m.sha(target.read_bytes())==DB,'external proof/target pin')
    verified=m.run(old,anchor,proof,0)
    m.need(verified['status']=='SUFFIX_REPLAY_COMPLETE' and verified['tick']==130000000,'anchor incomplete')
    with m.open_ro(anchor) as db:s,h,prefix=m.inspect(db)
    with m.open_ro(target) as db:end,eh,rows=m.inspect(db)
    m.need(rows[:len(prefix)]==prefix and len(prefix)==15 and len(rows)==18,'prefix/suffix scope')
    trace=[]
    for v,a,k,p,r,expected in rows[len(prefix):]:
        cmd=json.loads(p);s,receipt=d.apply(a,cmd,s,4);h=digest([h,a,cmd,receipt])
        m.need((v,k,p,r,expected)==(s['version'],cmd['key'],canonical(cmd),canonical(receipt),h),'suffix physics mismatch')
        trace.append(dict(version=v,tick=s['tick'],state_hash=digest(s),chain=h,receipt_hash=digest(receipt),steps=len(receipt['effects'])))
        print('REPLAY',json.dumps(trace[-1]),flush=True)
    m.need(s==end and h==eh and s['tick']==160000000,'suffix head mismatch')
    return s,h,trace


def run(old,archive,root,max_commands,seconds):
    m.need(type(max_commands) is int and 1<=max_commands<=10 and seconds>0,'command budget')
    started=time.monotonic();restore(archive,root)
    rows=[];failure=None
    with Transport():
        s,h,trace=verify_suffix(old,root);target=root/'run/f4.sqlite'
        certificate=dict(scope='actual suffix replay, pinned prior cumulative anchor',archive=ZIP,anchor_certificate=CERT,target=DB,state_hash=digest(s),chain=h,trace=trace)
        (root/'suffix_proof.json').write_text(json.dumps(certificate,sort_keys=True,indent=2)+'\n')
        dst=root/'extended.sqlite';m.need(not dst.exists() and not dst.is_symlink(),'destination exists')
        with target.open('rb') as src,dst.open('xb') as out:shutil.copyfileobj(src,out)
        m.need(m.sha(dst.read_bytes())==DB,'copy pin')
        class ExactOpening(d.World):
            opening=True
            def verify(self):
                if not self.opening:return super().verify()
                with d.tx(self.db):x,chain,_=m.inspect(self.db);m.need(x==s and chain==h,'opening mismatch')
                self.opening=False;return x
        w=ExactOpening(dst,4)
        try:
            for _ in range(max_commands):
                if time.monotonic()-started>=seconds:break
                x=w.snapshot();end=min(x['tick']+10_000_000,1_000_000_000)
                if end==x['tick']:break
                before=(digest(x),w.row()[1]);cmd=d.command(4,f'step-{end}',x['version'],'step',to=end)
                try:r=w.execute('coordinator',cmd,1)
                except Exception as e:
                    failure=dict(type=type(e).__name__,message=str(e),unchanged=before==(digest(w.snapshot()),w.row()[1]));break
                x=w.snapshot();ww,mm=d.b.totals(x['coast']['cells']);c=x['coast']
                rows.append(dict(tick=x['tick'],version=x['version'],state_hash=digest(x),chain=w.row()[1],receipt_hash=digest(r),water_residual_ng=ww-c['initial'][0]-c['rain']-c['sea_in']+c['sea_out'],solid_residual_ng=mm+c['solid_out']-c['initial'][1],solid_out_ng=c['solid_out'],steps=len(r['effects']),retries=sum(len(v['rejected_ns']) for v in r['effects'])))
                print('NEW',json.dumps(rows[-1]),flush=True)
                tmp=root/'progress.tmp';tmp.write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n');tmp.replace(root/'progress.json')
            with d.tx(w.db):final,chain,_=m.inspect(w.db)
        finally:w.close()
    result=dict(status='REJECTED' if failure else 'INCOMPLETE_GATE',replayed=trace,new=rows,failure=failure,final_tick=final['tick'],final_state_hash=digest(final),final_chain=chain,db_sha256=m.sha(dst.read_bytes()),db_bytes=dst.stat().st_size,elapsed_seconds=time.monotonic()-started,final_extended_physics_replay='NOT_RUN')
    (root/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');return result

if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:4]),int(sys.argv[4]),float(sys.argv[5])),sort_keys=True))
