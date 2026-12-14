"""Lossless final-DB delta against exact reconstructed round7 pins; no physics replay."""
import json,sys,zipfile
from pathlib import Path
from m1_coast_page_delta import pack,unpack,sha,safe,require
PINS={1:'b42f91304353cd2a2d3a900436074668b61a0bfd110b2c88c13e5f7c30537264',2:'c216a5c105c5dea3422b89f0d8f18c327ca2756c9167d449df107e31a6720f01',4:'a6b6212cc2f1157e83ed3348f7900a59808595f279de06ea449768c643d53aa2'}
BASE_ARCHIVE='61aa615de79978b18aa770eda4eefd1559df32f71c68e9968859a59b7323c3b1'
BASE_DELTA='749a2b050c7ddf506a1f585a1b7400ce58bc575706f7ad7fc48829892c597ca2'
def create(base,root,dst):
    require(not dst.exists(),'destination exists');m=dict(schema=1,base_archive=BASE_ARCHIVE,base_delta=BASE_DELTA,dbs={},other={});payload={}
    for f,pin in PINS.items():
        n=f'final/f{f}.sqlite';b=(base/f'f{f}.sqlite').read_bytes();t=(root/n).read_bytes();require(sha(b)==pin,'base DB pin');p,c=pack(b,t);pn=f'patch/f{f}.bin';payload[pn]=p;m['dbs'][n]=dict(base_name=f'f{f}.sqlite',base_sha256=pin,base_bytes=len(b),target_sha256=sha(t),target_bytes=len(t),patch_sha256=sha(p),patch=pn,blocks=c)
    paths=[root/'diagnostics.json',root/'round8_summary.json']+sorted(p for sub in ('work','run','stage') for p in (root/sub).rglob('*') if p.is_file() and p.suffix in ('.py','.json','.log','.exit') and not p.name.endswith('.tmp'))
    for p in paths:
        n=p.relative_to(root).as_posix();v=p.read_bytes();payload['other/'+n]=v;m['other'][n]=sha(v)
    with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,v in payload.items():z.writestr(n,v)
        z.writestr('MANIFEST.json',json.dumps(m,sort_keys=True,indent=2)+'\n')
    return m

def restore(base,delta,expected,dst):
    require(not dst.exists() and not dst.is_symlink() and sha(delta.read_bytes())==expected,'destination/delta pin')
    with zipfile.ZipFile(delta) as z:
        m=json.loads(z.read('MANIFEST.json'));require(m['schema']==1 and m['base_archive']==BASE_ARCHIVE and m['base_delta']==BASE_DELTA,'manifest identity')
        require(set(m['dbs'])=={f'final/f{f}.sqlite' for f in PINS},'database inventory');names={'MANIFEST.json'}|{v['patch'] for v in m['dbs'].values()}|{'other/'+n for n in m['other']};require(set(z.namelist())==names and len(z.namelist())==len(names) and all(safe(n) for n in names|set(m['dbs'])|set(m['other'])),'ZIP inventory')
        data={}
        for f,pin in PINS.items():
            n=f'final/f{f}.sqlite';p=m['dbs'][n];require(p['base_name']==f'f{f}.sqlite' and p['base_sha256']==pin,'base binding');data[n]=unpack((base/p['base_name']).read_bytes(),z.read(p['patch']),p)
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
