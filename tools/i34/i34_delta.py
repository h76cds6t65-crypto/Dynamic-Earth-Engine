"""I34 lossless delta over immutable I33 archive; not a physics replay."""
import hashlib, json, sys, zipfile
from pathlib import Path
from m1_coast_page_delta import pack, unpack, safe, require
BASE = '73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98'
PINS = {1:'d6e7c9053a44ce81fe58ec923fd19a5f4d97f0cb5ca6e7ce722f1aea2a91f0ea',2:'fabcff9daffd39d767d057910c5548784464f87a4479c241d57f35ecd90f6384',4:'777ef0da6b31ccbf5c01dae9854b719776eaa46efcf5db1f7a749ee445aa4431'}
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
        bm=read_checked(z)
        for n,h in bm.items():
            if n not in {f'run/f{f}.sqlite' for f in PINS}:require(file_sha(root/n)==h,'inherited payload changed: '+n)
        for f,pin in PINS.items():
            name=f'run/f{f}.sqlite';b=z.read(name);t=(root/name).read_bytes();require(sha(b)==pin,'base DB pin')
            patch,blocks=pack(b,t);pn=f'patch/f{f}.bin';payload[pn]=patch
            m['dbs'][name]=dict(base_sha256=pin,base_bytes=len(b),target_sha256=sha(t),target_bytes=len(t),patch=pn,patch_sha256=sha(patch),blocks=blocks)
    for p in sorted((root/'run').rglob('*')):
        if p.is_file() and p.relative_to(root).as_posix() not in bm:
            n=p.relative_to(root).as_posix();require(safe(n),'evidence path');v=p.read_bytes();payload[n]=v;m['evidence'][n]=sha(v)
    payload['recovery/i34_delta.py']=Path(__file__).read_bytes();m['evidence']['recovery/i34_delta.py']=sha(payload['recovery/i34_delta.py'])
    payload['DELTA_MANIFEST.json']=(json.dumps(m,sort_keys=True,indent=2)+'\n').encode()
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,v in payload.items():z.writestr(n,v)
        z.writestr('SHA256_MANIFEST.json',json.dumps({n:sha(v) for n,v in payload.items()},sort_keys=True,indent=2)+'\n')
    return m

def restore(base,delta,pin,dst):
    require(file_sha(base)==BASE and file_sha(delta)==pin and not dst.exists(),'archive pins/destination')
    with zipfile.ZipFile(base) as b,zipfile.ZipFile(delta) as z:
        bm=read_checked(b);zm=read_checked(z);m=json.loads(z.read('DELTA_MANIFEST.json'))
        require(m['schema']==1 and m['base_sha256']==BASE and set(m['dbs'])=={f'run/f{f}.sqlite' for f in PINS},'delta identity')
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
