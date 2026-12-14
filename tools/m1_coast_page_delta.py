"""Lossless research DB backup delta. Verify exact externally pinned base/target bytes."""
import hashlib,json,struct,sys,zipfile
from pathlib import Path,PurePosixPath
BLOCK=4096
BASE='61aa615de79978b18aa770eda4eefd1559df32f71c68e9968859a59b7323c3b1'
MAX=512*1024*1024

def sha(x):return hashlib.sha256(x).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def safe(name):
    p=PurePosixPath(name);return bool(name) and not p.is_absolute() and p.as_posix()==name and '..' not in p.parts and '\\' not in name

def pack(base,target):
    require(len(base)%BLOCK==len(target)%BLOCK==0 and len(target)<=MAX,'page shape')
    out=bytearray();count=0
    for i in range(len(target)//BLOCK):
        v=target[i*BLOCK:(i+1)*BLOCK]
        if v!=base[i*BLOCK:(i+1)*BLOCK]:out.extend(struct.pack('>I',i)+v);count+=1
    return bytes(out),count

def unpack(base,patch,p):
    require(sha(base)==p['base_sha256'] and len(base)==p['base_bytes'],'base database pin')
    size=p['target_bytes'];require(type(size) is int and 0<size<=MAX and size%BLOCK==0,'target size')
    require(sha(patch)==p['patch_sha256'] and len(patch)==p['blocks']*(BLOCK+4),'patch pin')
    data=bytearray(base[:size]);data.extend(b'\0'*(size-len(data)));prev=-1
    for off in range(0,len(patch),BLOCK+4):
        i=struct.unpack('>I',patch[off:off+4])[0];require(prev<i<size//BLOCK,'block index');prev=i;data[i*BLOCK:(i+1)*BLOCK]=patch[off+4:off+4+BLOCK]
    require(sha(data)==p['target_sha256'],'target pin');return bytes(data)

def create(basezip,root,dst):
    require(sha(basezip.read_bytes())==BASE and not dst.exists(),'base archive/destination')
    paths={'run/f1.sqlite':'run/f1.sqlite','run/f2.sqlite':'run/f2.sqlite','run/f4.sqlite':'run/f4.sqlite','stage/f4_210.sqlite':'run/f4.sqlite'}
    manifest=dict(schema=1,block=BLOCK,base_zip_sha256=BASE,dbs={},other={});payload={}
    with zipfile.ZipFile(basezip) as z:
        for n,bn in paths.items():
            b=z.read(bn);t=(root/n).read_bytes();p,c=pack(b,t);pn='patch/'+n+'.bin';payload[pn]=p
            manifest['dbs'][n]=dict(base_path=bn,base_sha256=sha(b),base_bytes=len(b),target_sha256=sha(t),target_bytes=len(t),patch=pn,patch_sha256=sha(p),blocks=c)
        for path in sorted([p for n in ('work','run','stage') for p in (root/n).rglob('*') if p.is_file() and p.suffix not in ('.sqlite','.tmp','.pyc')]+[root/'diagnostics.json',root/'round7_summary.json']):
            n=path.relative_to(root).as_posix();raw=path.read_bytes();payload['other/'+n]=raw;manifest['other'][n]=sha(raw)
    with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,v in payload.items():z.writestr(n,v)
        z.writestr('DELTA_MANIFEST.json',json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    return manifest

def restore(basezip,delta,expected,dst):
    require(not dst.exists() and not dst.is_symlink(),'destination exists');require(sha(basezip.read_bytes())==BASE and sha(delta.read_bytes())==expected,'archive pin')
    with zipfile.ZipFile(basezip) as b,zipfile.ZipFile(delta) as z:
        m=json.loads(z.read('DELTA_MANIFEST.json'));require(m['schema']==1 and m['block']==BLOCK and m['base_zip_sha256']==BASE,'manifest identity')
        require(set(m['dbs'])=={'run/f1.sqlite','run/f2.sqlite','run/f4.sqlite','stage/f4_210.sqlite'},'DB inventory')
        names={'DELTA_MANIFEST.json'}|{p['patch'] for p in m['dbs'].values()}|{'other/'+n for n in m['other']}
        require(len(z.namelist())==len(names) and set(z.namelist())==names and all(safe(n) for n in names|set(m['dbs'])|set(m['other'])),'ZIP inventory')
        data={n:unpack(b.read(p['base_path']),z.read(p['patch']),p) for n,p in m['dbs'].items()}
        for n,h in m['other'].items():
            require(n not in data,'duplicate destination');raw=z.read('other/'+n);require(sha(raw)==h,'other pin');data[n]=raw
        dst.mkdir()
        for n,v in data.items():
            p=dst/n;p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as out:out.write(v)
            require(sha(p.read_bytes())==sha(v),'write pin')
    return len(data)
if __name__=='__main__':
    if sys.argv[1]=='create':print(json.dumps(create(*map(Path,sys.argv[2:5])),sort_keys=True))
    elif sys.argv[1]=='restore':print(restore(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],Path(sys.argv[5])))
    else:raise ValueError('operation')
