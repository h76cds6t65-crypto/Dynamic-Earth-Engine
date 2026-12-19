"""Bounded-memory I66/I68/I70 raw page restoration for historical tests.

Start with independently authenticated, extracted archives. Retain the
original structural validators, base and target hashes, size limits and
strictly increasing page numbers. Never modify a parent or existing output.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

from growth_probe import settled, digest

PAGE = 4096
MAX = 512*1024**2


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def fresh(dest):
    require(not any(os.path.lexists(str(dest)+s) for s in ("","-wal","-journal","-shm")), "destination conflict")


def apply(base, patch, meta, expected, dest, inspect):
    settled(base)
    fresh(dest)
    size, count = meta['target_bytes'], meta['blocks']
    require(not os.path.lexists(dest) and dest.parent.is_dir(), 'fresh destination')
    require(type(size) is int and 0<size<=MAX and size%PAGE==0
            and type(count) is int and 0<=count<=size//PAGE
            and patch.stat().st_size==count*(PAGE+4), 'shape')
    require(base.stat().st_size==meta['base_bytes'] and digest(base)==meta['base_sha256']
            and expected['parent_sha256']==meta['base_sha256']
            and expected['db_sha256']==meta['target_sha256']
            and expected['db_bytes']==size, 'pins')
    h = hashlib.sha256()
    with TemporaryDirectory(dir=dest.parent) as d:
        path = Path(d)/'restored.sqlite'
        with base.open('rb') as src, patch.open('rb') as delta, path.open('xb') as out:
            next_page = 0
            def copy_until(stop):
                nonlocal next_page
                src.seek(next_page*PAGE)
                while next_page<stop:
                    n = min(stop-next_page,256)
                    out.write(src.read(n*PAGE).ljust(n*PAGE,b'\0'))
                    next_page += n
            for _ in range(count):
                raw = delta.read(PAGE+4)
                number = int.from_bytes(raw[:4],'big')
                require(len(raw)==PAGE+4 and next_page<=number<size//PAGE,'page order or truncation')
                h.update(raw)
                if number>next_page:
                    copy_until(number)
                out.write(raw[4:])
                next_page += 1
            require(not delta.read(1) and h.hexdigest()==meta['patch_sha256'],'patch bytes')
            copy_until(size//PAGE)
            out.flush()
            os.fsync(out.fileno())
        require(digest(path)==expected['db_sha256'],'wrong output')
        result = inspect(base,path,expected)
        settled(base)
        fresh(dest)
        settled(path)
        require(digest(path)==expected['db_sha256'] and digest(base)==expected['parent_sha256']
                and digest(patch)==meta['patch_sha256'],'input or output changed')
        os.link(path,dest)
        fd = os.open(dest.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return result


def rebuild(root, revision, f):
    def read(p):
        return json.loads(p.read_text())
    target = root/revision
    if revision=='I66' and f==1:
        verify = runpy.run_path(str(target/'restore_coarse.py'))['verify']
        return apply(root/'I65/f1_resume.sqlite',target/'coarse_pages.bin',read(target/'delta.json'),
                     read(target/'f1_result.json'),target/'f1.sqlite',verify)
    require((revision=='I68' and f in (1,2,4)) or (revision=='I70' and f in (2,4)),'revision')
    source = 'I68' if revision=='I70' else ('I66' if f==1 else 'I65')
    name = f'f{f}.sqlite'
    data = target/'delta'/f'f{f}'
    sys.path.insert(0,str(target))
    try:
        check = runpy.run_path(str(target/'checkpoint.py'))['inspect']
    finally:
        sys.path.pop(0)
    def audit(parent,path,expected):
        result = check(parent,path,f)
        require(result==expected,'structural evidence')
        return result
    return apply(root/source/name,data/'pages.bin',read(data/'delta.json'),
                 read(data/'structural.json'),target/name,audit)


if __name__=='__main__':
    print(json.dumps(rebuild(Path(os.environ['M1_ROOT']).resolve(),sys.argv[1],int(sys.argv[2]))))
