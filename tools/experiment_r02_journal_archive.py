import json,tempfile,zlib
from pathlib import Path
from src.m0 import canonical,digest
from src.m0_v2 import connect
from src.r02_joint_checkpoint import Journal
from src.r02_journal_archive import export,verify,records,lookup,decode,encode,MAX_BYTES
from tools.experiment_r02_worker_checkpoint import cases,DT


def fixture(path,c,x,n):
    j=Journal(path,c,x)
    for _ in range(n):j.commit(j.head()[0],DT,1)
    return j


def reject(fn):
    try:fn()
    except (ValueError,FileExistsError):return 1
    raise AssertionError('unexpected acceptance')


def science():
    rows=[];rejects=0
    with tempfile.TemporaryDirectory() as tmp:
        for i,(axis,a,b,dry,c,x) in enumerate(cases()):
            if axis:continue
            # Longer than prior four-step screen; exact denominator growth remains.
            path=Path(tmp)/f'{i}.db';dest=Path(tmp)/f'{i}.archive'
            j=fixture(path,c,x,8);expected=j.head()[0];ref=j.verify();size=path.stat().st_size
            assert export(j,dest,expected)==ref
            db=connect(dest);assert verify(j,db,expected)==ref
            original=tuple(j.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'))
            assert original==tuple(records(db)) and all(lookup(db,k)==r for k,r in enumerate(original))
            assert j.verify()==ref and path.stat().st_size==size
            segs=db.execute('SELECT lo,hi,n,pin,blob FROM segments ORDER BY lo').fetchall()
            rows.append(dict(sides=[a,b],dry=dry,rows=len(original),steps=8,source_bytes=size,archive_bytes=dest.stat().st_size,raw_segment_bytes=sum(r[2] for r in segs),compressed_bytes=sum(len(r[4]) for r in segs),max_segment_bytes=max(r[2] for r in segs),segments=len(segs),first_step_body_bytes=len(original[1][2].encode()),last_step_body_bytes=len(original[-1][2].encode()),head=expected[-1]))
            if i==0:
                rejects+=reject(lambda:export(j,path,expected))
                rejects+=reject(lambda:verify(j,db,expected[:-1]+('wrong',)))
                rejects+=reject(lambda:lookup(db,99))
                lo,hi,n,pin,blob=segs[0]
                for bad in ((lo,hi,n,pin,blob[:-1]),(lo,hi,n,pin,blob+b'x'),(lo,hi,n,'0'*64,blob),(lo,hi,MAX_BYTES+1,pin,blob),(lo,hi,1,pin,zlib.compress(b'x'*100)),(lo+1,hi+1,n,pin,blob)):
                    rejects+=reject(lambda:decode(bad))
                db.execute('DELETE FROM segments WHERE lo=?',(lo,));rejects+=reject(lambda:verify(j,db,expected));db.execute('INSERT INTO segments VALUES(?,?,?,?,?)',segs[0])
                # Recompress and rehash a changed physical receipt: byte integrity alone is insufficient.
                rr=list(decode(segs[0]));seq,_,raw=rr[1];body=json.loads(raw);body['seams'][0][-1][3]=['0x1','0x1'];rr[1]=(seq,digest(body),canonical(body))
                db.execute('UPDATE segments SET n=?,pin=?,blob=? WHERE lo=?',(*encode(rr),lo));rejects+=reject(lambda:verify(j,db,expected))
                db.execute('UPDATE segments SET n=?,pin=?,blob=? WHERE lo=?',(n,pin,blob,lo));assert verify(j,db,expected)==ref
            j.close();assert verify(j,db,expected)==ref
            db.close()
    return dict(scope='non-destructive archive copy, fixed-bed 8 one-step windows',cases=rows,rejections=rejects)

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
