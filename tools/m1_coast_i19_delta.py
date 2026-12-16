"""Lossless final-DB delta against exact reconstructed I18 pins; no physics replay."""
import json,sys,zipfile
from pathlib import Path
from m1_coast_page_delta import pack,unpack,sha,safe,require
PINS={1:'30e6610526e880fdfd71611efa048d46ad5ad4f82dcd44507dc7be3b4c1ce43e',2:'6c1a05a86fc698e46cc0a9c87619bee9d702cb6915a2917ef880ad8de4fe4c97',4:'1fed8d8d2888f319976968c9a0ee4efcf112daba87a105b41693e7ea3a487d30'}
BASE_ARCHIVE='b641b19a5e6eb7c5f1d9402f12cd55cbb3c101902eb4b02b6b52cff5892b9a68'
BASE_DELTA='a0b1f7419c9dfeb3222cc09582d3e42dc50f7a86729752de29700300f2ad866e'
def create(base,root,dst):
    require(not dst.exists(),'destination exists');m=dict(schema=1,base_archive=BASE_ARCHIVE,base_delta=BASE_DELTA,dbs={},other={});payload={}
    for f,pin in PINS.items():
        n=f'final/f{f}.sqlite';b=(base/f'f{f}.sqlite').read_bytes();t=(root/n).read_bytes();require(sha(b)==pin,'base DB pin');p,c=pack(b,t);pn=f'patch/f{f}.bin';payload[pn]=p;m['dbs'][n]=dict(base_name=f'f{f}.sqlite',base_sha256=pin,base_bytes=len(b),target_sha256=sha(t),target_bytes=len(t),patch_sha256=sha(p),patch=pn,blocks=c)
    paths=[root/'diagnostics.json',root/'i19_summary.json']+sorted(p for sub in ('work','run','stage') for p in (root/sub).rglob('*') if p.is_file() and p.suffix in ('.py','.json','.log','.exit') and not p.name.endswith('.tmp'))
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
