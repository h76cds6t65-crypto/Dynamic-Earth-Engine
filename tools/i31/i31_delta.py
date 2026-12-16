"""I31 lossless delta over immutable I30 archive; not a physics replay."""
import hashlib, json, sys, zipfile
from pathlib import Path
from m1_coast_page_delta import pack, unpack, safe, require
BASE = 'a53487dce02c4e3da541b75f9ef755ebb6bbb1f195a07621b517404f8e58792f'
PINS = {1:'9aa636e2fa0f1df40448d652d68badc5bce1468b3781dae27be10a60a976f24d',2:'b640e3bee5ee81e72401def313805ea3944f4218852b38794a07405f1af01d96',4:'5ce09f6dc13604e069177d0f3aac82536ebc75ce0ae73acbc6686b83040e0daf'}
def sha(raw): return hashlib.sha256(raw).hexdigest()
def file_sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def read_checked(z):
    m=json.loads(z.read('SHA256_MANIFEST.json'))
    require(set(z.namelist())==set(m)|{'SHA256_MANIFEST.json'} and len(z.namelist())==len(m)+1 and all(safe(n) for n in m),'archive inventory')
    for n,h in m.items():
        with z.open(n) as f: require(hashlib.file_digest(f,'sha256').hexdigest()==h,'payload '+n)
    return m

def create(base, root, dst):
    require(file_sha(base)==BASE and not dst.exists(),'base or destination')
    m=dict(schema=1,base_sha256=BASE,dbs={},evidence={}); payload={}
    with zipfile.ZipFile(base) as z:
        read_checked(z)
        for f,pin in PINS.items():
            name=f'newrun/f{f}.sqlite';b=z.read(name);t=(root/name).read_bytes();require(sha(b)==pin,'base DB pin')
            patch,blocks=pack(b,t);pn=f'patch/f{f}.bin';payload[pn]=patch
            m['dbs'][name]=dict(base_sha256=pin,base_bytes=len(b),target_sha256=sha(t),target_bytes=len(t),patch=pn,patch_sha256=sha(patch),blocks=blocks)
    for p in sorted((root/'evidence_i31').rglob('*')):
        if p.is_file():
            n=p.relative_to(root).as_posix();require(safe(n),'evidence path');v=p.read_bytes();payload[n]=v;m['evidence'][n]=sha(v)
    payload['recovery/i31_delta.py']=Path(__file__).read_bytes();m['evidence']['recovery/i31_delta.py']=sha(payload['recovery/i31_delta.py'])
    payload['DELTA_MANIFEST.json']=(json.dumps(m,sort_keys=True,indent=2)+'\n').encode()
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,v in payload.items():z.writestr(n,v)
        z.writestr('SHA256_MANIFEST.json',json.dumps({n:sha(v) for n,v in payload.items()},sort_keys=True,indent=2)+'\n')
    return m

def restore(base,delta,pin,dst):
    require(file_sha(base)==BASE and file_sha(delta)==pin and not dst.exists(),'archive pins/destination')
    with zipfile.ZipFile(base) as b,zipfile.ZipFile(delta) as z:
        bm=read_checked(b);zm=read_checked(z);m=json.loads(z.read('DELTA_MANIFEST.json'))
        require(m['schema']==1 and m['base_sha256']==BASE and set(m['dbs'])=={f'newrun/f{f}.sqlite' for f in PINS},'delta identity')
        require(set(zm)=={'DELTA_MANIFEST.json'}|{p['patch'] for p in m['dbs'].values()}|set(m['evidence']),'delta inventory')
        require(all(safe(n) and n not in bm for n in m['evidence']),'evidence collision')
        dst.mkdir()
        for n,h in bm.items():
            p=dst/n;p.parent.mkdir(parents=True,exist_ok=True)
            if n in m['dbs']:
                q=m['dbs'][n];f=int(Path(n).stem[1:]);require(q['base_sha256']==PINS[f],'DB binding');raw=unpack(b.read(n),z.read(q['patch']),q)
                with p.open('xb') as out:out.write(raw)
                require(file_sha(p)==q['target_sha256'],'target write pin')
            else:
                with b.open(n) as src,p.open('xb') as out:
                    import shutil;shutil.copyfileobj(src,out)
                require(file_sha(p)==h,'base write pin')
        for n,h in m['evidence'].items():
            raw=z.read(n);require(sha(raw)==h,'evidence hash');p=dst/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        output={p.relative_to(dst).as_posix():file_sha(p) for p in sorted(dst.rglob('*')) if p.is_file()}
        (dst/'SHA256_MANIFEST.json').write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')
    return len(output)
if __name__=='__main__':
    if sys.argv[1]=='create':print(json.dumps(create(*map(Path,sys.argv[2:5])),sort_keys=True,indent=2))
    elif sys.argv[1]=='restore':print(restore(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],Path(sys.argv[5])))
    else:raise ValueError('operation')
