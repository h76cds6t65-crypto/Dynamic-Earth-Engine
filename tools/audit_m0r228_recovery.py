"""Bounded read-only verification of a restored payload; no extraction or authority."""
import argparse
import gc
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import statistics
import time
import tracemalloc


def entries(manifests):
    found = {}
    for manifest in manifests:
        for line in manifest.splitlines():
            m = re.fullmatch(r'([0-9a-f]{64})  ([^\\\x00\r\n]+)', line)
            if not m:
                raise ValueError('malformed manifest line')
            pin, name = m.groups()
            p = PurePosixPath(name)
            if p.is_absolute() or p.as_posix() != name or any(x in ('.', '..') for x in p.parts) or not p.parts or name in found:
                raise ValueError('invalid or duplicate path: '+name)
            found[name] = pin
    if not found:
        raise ValueError('empty manifest')
    return found


def verify(root, manifests, *, streaming=False):
    root = Path(root).resolve(strict=True)
    rows = entries(manifests)
    out = {}
    for name, pin in sorted(rows.items()):
        p = root
        for part in PurePosixPath(name).parts:
            p = p / part
            if p.is_symlink():
                raise ValueError('symlink: '+name)
        if not p.is_file():
            raise ValueError('missing/nonregular file: '+name)
        if streaming:
            h = hashlib.sha256()
            with p.open('rb') as f:
                for block in iter(lambda: f.read(262144), b''):
                    h.update(block)
            actual = h.hexdigest()
        else:
            actual = hashlib.sha256(p.read_bytes()).hexdigest()
        if actual != pin:
            raise ValueError('digest mismatch: '+name)
        out[name] = actual
    return out


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'))


def science(root, manifests):
    a = verify(root, manifests)
    b = verify(root, manifests, streaming=True)
    if a != b:
        raise AssertionError('changed verification result')
    return dict(entries=len(a), bytes=sum((Path(root)/p).stat().st_size for p in a), result_sha256=hashlib.sha256(canonical(a).encode()).hexdigest())


def cost(root, manifests):
    ref=verify(root, manifests)
    pairs=[]
    for i in range(5):
        row={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            gc.collect(); t=time.perf_counter_ns()
            result=verify(root, manifests, streaming=mode)
            row['stream' if mode else 'read']=time.perf_counter_ns()-t
            assert result==ref
        pairs.append(row)
    peaks={}
    for mode in (False,True):
        gc.collect();tracemalloc.start()
        try:
            result=verify(root,manifests,streaming=mode)
            peaks['stream' if mode else 'read']=tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        assert result==ref
    ratios=[p['stream']/p['read'] for p in pairs]
    median=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=median,wins=wins,peak_bytes=peaks,screen=median<=.95 and wins>=4 and peaks['stream']<=1.05*peaks['read'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('manifest',type=Path,nargs='+');p.add_argument('--cost',action='store_true');a=p.parse_args()
    if not __debug__:raise SystemExit('assertions required')
    print(canonical((cost if a.cost else science)(a.root,[m.read_text() for m in a.manifest])))
