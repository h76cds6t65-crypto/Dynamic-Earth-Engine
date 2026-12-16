"""Create a byte-preserving Dots delivery set; never overwrite original or parts."""
import hashlib,json,sys,zipfile
from pathlib import Path
LIMIT=19_000_000

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def create(p,tag,metadata,manifest):
    assert p.is_file() and p.stat().st_size>0 and not manifest.exists()
    size=p.stat().st_size; original=sha(p);parts=[]
    if size<=LIMIT:
        parts=[dict(order=1,name=p.name,size_bytes=size,sha256=original)]
        method='single unchanged ZIP'
    else:
        method='raw byte concatenation in ascending part order';h=hashlib.sha256();total=0
        with p.open('rb') as src:
            i=0
            while raw:=src.read(LIMIT):
                i+=1;q=p.with_name(p.name+f'.part{i:03d}')
                with q.open('xb') as out:out.write(raw)
                parts.append(dict(order=i,name=q.name,size_bytes=q.stat().st_size,sha256=sha(q)))
        for entry in parts:
            q=p.with_name(entry['name']);raw=q.read_bytes();assert hashlib.sha256(raw).hexdigest()==entry['sha256'] and len(raw)==entry['size_bytes'];h.update(raw);total+=len(raw)
        assert total==size and h.hexdigest()==original
    assert sha(p)==original and all(x['size_bytes']<20_000_000 for x in parts)
    with zipfile.ZipFile(p) as z:assert z.testzip() is None
    j=dict(schema=1,filename=p.name,size_bytes=size,sha256=original,part_count=len(parts),parts=parts,merge_method=method,local_reassembly='PASS',release_tag=tag,remote_status='PENDING_TRANSFER',cleanup_authorized=False,metadata=metadata)
    with manifest.open('x',encoding='utf-8') as f:json.dump(j,f,indent=2,sort_keys=True);f.write('\n')
    return j
if __name__=='__main__':
    p,tag,metadata,manifest=sys.argv[1:];print(json.dumps(create(Path(p),tag,json.loads(Path(metadata).read_text()),Path(manifest)),indent=2))
