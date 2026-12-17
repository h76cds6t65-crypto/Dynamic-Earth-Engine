"""Stage pinned I46-I51 candidates without modifying frozen sources or databases.
Source-only recovery: I33 positive bytes are unchanged by I34-I36 deltas.
Not a full I36 world restore or formal admission. Python 3.13.5 / Node 22.16.0.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
import zipfile

BASE = '73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98'
CARBON = '8f1da2c023dbfcab4cd3a0ab1490d60f386386c06db716836ecdba66668d5eda'
PINS = {
    'i46/replay_environment_check.py':'f082b2319b7acb73ec49013db3cbcd8b703e2219',
    'i46/src/m1_coast_solid_carbon.py':'00dbd17a2109be5aff8c4a583e757c642056d50c',
    'i46/tests/test_m1_coast_solid_carbon.py':'a334137b8a6bd540de0f1667e29ae3ef89f10b97',
    'i47/src/r02_integer_solid_remap.py':'a3f49397d74a0ba8658dbeab6689689cf1c9c995',
    'i47/tests/test_r02_integer_solid_remap.py':'e3c125df26a7f2961ebedc5b6f8b4bc7c3f462c6',
    'i48/src/r02_integer_solid_epoch.py':'5a17d1c8311f2599cd2eb478659af29a1a6ba327',
    'i48/test_summary.txt':'967d8dd2d03cc90136917129b563427ce3910fc3',
    'i48/tests/test_r02_integer_solid_epoch.py':'4d7d0c81b9c525c1917613d0aeb44475ff38a57a',
    'i49/src/r02_integer_subcycle.py':'bdcb693a02b49eb41ca88d79ccf5b7716a61995c',
    'i49/test_summary.txt':'e82bc03a992d89c1dec1a3d44dfc47e27b10c994',
    'i49/tests/test_r02_integer_subcycle.py':'6d1491a53ac6f1bbb52ea7e6655cb936c39b65b3',
    'i50/src/coast_mixed_support.py':'c8b32bc5e32f70946efa61f615023e44be9498b4',
    'i50/test_summary.txt':'844425d1b50671e6fa7c75fe384e35a6e7cbf85f',
    'i50/tests/test_coast_mixed_support.py':'f2f07198f8633f389de8b66e8ede8a2c2db031c2',
    'i51/src/coast_mixed_surface.py':'bb681a27e5c3a01384b56f1c133fd979dee7edc9',
    'i51/test_summary.txt':'c53797d5902f5f4454a926ae5d3a97b870fb5861',
    'i51/tests/test_coast_mixed_surface.py':'16dd1bc5afd1767eec37530159f0b5e52ba7c947',
}


def need(ok, msg):
    if not ok: raise ValueError(msg)


def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def extract(zpath, expected, count, predicate, out):
    need(sha(zpath)==expected, 'archive SHA256 mismatch')
    with zipfile.ZipFile(zpath) as z:
        m=json.loads(z.read('SHA256_MANIFEST.json'))
        need(len(m)==count and len(z.namelist())==count+1 and set(z.namelist())==set(m)|{'SHA256_MANIFEST.json'}, 'archive inventory')
        n=0
        for name, h in m.items():
            if not predicate(name): continue
            p=PurePosixPath(name)
            need(not p.is_absolute() and '..' not in p.parts and p.as_posix()==name, 'unsafe member')
            raw=z.read(name);need(hashlib.sha256(raw).hexdigest()==h,'member SHA256 mismatch')
            dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw);n+=1
        return n


def prepare(checkout, base, carbon, dest, through=51):
    need(46<=through<=51, 'phase')
    need(not dest.exists() and not dest.is_symlink(), 'destination already exists')
    selected={k:v for k,v in PINS.items() if int(k[1:3])<=through}
    payload={}
    for name,want in selected.items():
        p=checkout/'integration'/name
        need(p.is_file() and not p.is_symlink(),'missing source: '+name)
        raw=p.read_bytes();need(blob(raw)==want,'source blob mismatch: '+name);payload[name]=raw
    with tempfile.TemporaryDirectory(prefix='.i53-',dir=dest.parent) as tmp:
        stage=Path(tmp)/'stage';stage.mkdir()
        n=extract(base,BASE,438,lambda s:s.startswith('positive/'),stage/'base')
        need(n==380,'positive source count')
        c=extract(carbon,CARBON,15,lambda s:s.startswith('candidate/') or s.startswith('src/') or s.startswith('tests/') or s=='replay_environment_check.py',stage/'i46')
        for name,raw in payload.items():
            _,rel=name.split('/',1)
            if not rel.endswith('.py'): continue
            if name.startswith('i46/'):
                need((stage/'i46'/rel).read_bytes()==raw,'I46 public/archive source mismatch')
            out=stage/'overlay'/rel;out.parent.mkdir(parents=True,exist_ok=True)
            need(not out.exists(),'overlay collision');out.write_bytes(raw)
        need(not dest.exists() and not dest.is_symlink(),'destination changed')
        stage.rename(dest)
    return dict(status='STAGED_NOT_ADMITTED',through=through,public_blobs=len(selected),base_sources=n,i46_selected_members=c)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('checkout','base','carbon','destination'): p.add_argument(arg,type=Path)
    p.add_argument('--through',type=int,default=51)
    a=p.parse_args();print(json.dumps(prepare(a.checkout,a.base,a.carbon,a.destination,a.through),sort_keys=True))
