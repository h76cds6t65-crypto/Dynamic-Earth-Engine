"""Run only after independently checking this script's SHA-256 from the instructions.
Arguments: private parts directory, expected external manifest hash, new extraction dir.
Uses only Python standard library. Does not execute code from the archives.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import zipfile
import sys


def require(truth,reason):
    if not truth:
        raise ValueError(reason)


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def check(path,record):
    require(path.is_file() and not path.is_symlink() and path.name==record['name']
            and path.stat().st_size==record['size_bytes'] and sha(path)==record['sha256'],path.name)


def unpack(path,record,dest):
    check(path,record)
    with zipfile.ZipFile(path) as archive:
        files=archive.namelist()
        require(len(files)==len(set(files))==record['members'] and archive.testzip() is None,'count/CRC')
        mf='SHA256_MANIFEST.json'
        raw=archive.read(mf)
        require(hashlib.sha256(raw).hexdigest()==record['internal_manifest_sha256'],'inner manifest')
        listed=json.loads(raw)
        require(set(files)==set(listed)|{mf} and mf not in listed,'exact set')
        dest.mkdir()
        for name in files:
            rel=PurePosixPath(name)
            require(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name and
                    rel.as_posix()==name and ':' not in name and not name.endswith('/'),'member path')
            file=dest/rel
            file.parent.mkdir(exist_ok=True,parents=True)
            with archive.open(name) as src,file.open('xb') as dst:
                shutil.copyfileobj(src,dst,2**20)
            if name!=mf:
                require(sha(file)==listed[name],name)


def run(src,trust,dest):
    p=src/'M1_I73_AMR_f1_manifest.json'
    data=p.read_bytes()
    require(hashlib.sha256(data).hexdigest()==trust,'external manifest')
    doc=json.loads(data)
    require(not os.path.lexists(dest) and dest.parent.is_dir(),'fresh destination')
    archive=doc['full']
    require(archive['name']=='M1_I73_AMR_f1_FULL.zip','world archive')
    parts=archive['parts']
    require(len(parts)>0 and {x.name for x in src.glob(archive['name']+'.part*')}==
            {x['name'] for x in parts},'part set')
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        tmp=Path(d)
        merged=tmp/archive['name']
        with merged.open('xb') as out:
            for i,a in enumerate(parts,1):
                require(a['order']==i and a['name']==archive['name']+f'.part{i:03}'
                        and 0<a['size_bytes']<20000000,'part order')
                part=src/a['name']
                check(part,a)
                with part.open('rb') as f:
                    shutil.copyfileobj(f,out,2**20)
        unpack(merged,archive,dest)
    check(dest/'world'/doc['database']['name'],doc['database'])
    check(dest/'world'/'writer.json',doc['writer'])
    print('PASS byte transport only. Restore verified inputs and run inventory and replay separately.')


if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
