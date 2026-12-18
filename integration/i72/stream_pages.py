"""Bounded-memory lossless I33 page deltas for larger databases.

Retain the original sequence of 4-byte page indices and 4096-byte pages.
Independent bounded libzstd frames avoid whole-file compression buffers.
Only use with authenticated metadata, verified base DBs and closed writers.
"""
import argparse
import ctypes as C
from ctypes.util import find_library
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import tempfile

BLOCK = 4096
RECORD = 4 + BLOCK
FRAME_RECORDS = 4096
MAX_DB = 4 * 1024**3
FORMAT = 'i33-pages-zstd8-v1'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def settled(p):
    require(p.is_file() and not any(os.path.lexists(str(p)+s) for s in
            ('-journal','-wal','-shm')), 'missing or unsettled database')


class Zstd:
    """One-shot API. Bound both allocations before requesting a decode."""
    def __init__(self):
        name = find_library('zstd')
        if not name:
            raise RuntimeError('libzstd is required')
        self.lib = C.CDLL(name)
        ptr, size = C.c_void_p, C.c_size_t
        for fn, result, args in [
            ('compressBound', size, [size]),
            ('compress', size, [ptr,size,ptr,size,C.c_int]),
            ('decompress', size, [ptr,size,ptr,size]),
            ('findFrameCompressedSize', size, [ptr,size]),
            ('isError', C.c_uint, [size]),
            ('versionNumber', C.c_uint, []),
        ]:
            call = getattr(self.lib, 'ZSTD_'+fn)
            call.restype, call.argtypes = result, args
        self.version = self.lib.ZSTD_versionNumber()

    def encode(self, raw):
        require(0 < len(raw) <= FRAME_RECORDS*RECORD and len(raw)%RECORD == 0, 'record size')
        capacity = self.lib.ZSTD_compressBound(len(raw))
        buf = C.create_string_buffer(capacity)
        used = self.lib.ZSTD_compress(buf, capacity, raw, len(raw), 8)
        require(not self.lib.ZSTD_isError(used) and 0 < used <= capacity, 'Zstd encode')
        return buf[:used]

    def decode(self, data, count):
        require(type(count) is int and 0 < count <= FRAME_RECORDS, 'frame record count')
        size = count * RECORD
        require(0 < len(data) <= self.lib.ZSTD_compressBound(size)
                and self.lib.ZSTD_findFrameCompressedSize(data, len(data)) == len(data),
                'incomplete or multiple frames')
        buf = C.create_string_buffer(size)
        require(self.lib.ZSTD_decompress(buf, size, data, len(data)) == size, 'Zstd decode')
        return buf.raw


def shape(n):
    return type(n) is int and 0 < n <= MAX_DB and n % BLOCK == 0


def pack(base, target, path):
    settled(base)
    settled(target)
    n, size = base.stat().st_size, target.stat().st_size
    require(shape(n) and shape(size) and n <= size, 'append-only SQLite shape')
    old_pin, new_pin = sha(base), sha(target)
    codec, raw = Zstd(), bytearray()
    digest, frames = hashlib.sha256(), []
    with base.open('rb') as a, target.open('rb') as b, path.open('xb') as dst:
        for i in range(size//BLOCK):
            page = b.read(BLOCK)
            require(len(page) == BLOCK, 'short target page')
            if i*BLOCK >= n or page != a.read(BLOCK):
                raw.extend(struct.pack('>I', i))
                raw.extend(page)
            if raw and (len(raw) == FRAME_RECORDS*RECORD or i+1 == size//BLOCK):
                digest.update(raw)
                chunk = codec.encode(bytes(raw))
                dst.write(chunk)
                frames.append([len(chunk), len(raw)//RECORD])
                raw.clear()
    settled(base)
    settled(target)
    require(sha(base) == old_pin and sha(target) == new_pin, 'input changed')
    return dict(format=FORMAT, base_bytes=n, base_sha256=old_pin, target_bytes=size,
                target_sha256=new_pin, blocks=sum(x[1] for x in frames),
                patch_sha256=digest.hexdigest(), frames=frames, stored_bytes=path.stat().st_size,
                stored_sha256=sha(path), encoder_libzstd=codec.version)


def restore(base, path, meta, expected, dest, inspect=None):
    """Publish only after pin checks and optional structural validation succeed."""
    settled(base)
    require(not os.path.lexists(dest) and dest.parent.is_dir(), 'fresh destination')
    n, size = meta['base_bytes'], meta['target_bytes']
    require(meta['format'] == FORMAT and shape(n) and shape(size) and n <= size
            and n == base.stat().st_size and sha(base) == meta['base_sha256'], 'base pin')
    require(size == expected['db_bytes'] and meta['target_sha256'] == expected['db_sha256']
            and expected['parent_sha256'] == meta['base_sha256'], 'target identity')
    frames = meta['frames']
    require(type(meta['blocks']) is int and 0 <= meta['blocks'] <= size//BLOCK
            and len(frames) == (meta['blocks']+FRAME_RECORDS-1)//FRAME_RECORDS, 'patch dimensions')
    require(path.stat().st_size == meta['stored_bytes'] and sha(path) == meta['stored_sha256'],
            'compressed patch pin')
    codec = Zstd()
    digest, count, last = hashlib.sha256(), 0, -1
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'restoring.sqlite'
        shutil.copyfile(base, stage)
        with stage.open('r+b') as dst, path.open('rb') as src:
            dst.truncate(size)
            for length, records in frames:
                require(type(records) is int and records == min(FRAME_RECORDS, meta['blocks']-count)
                        and type(length) is int and 0 < length <= codec.lib.ZSTD_compressBound(records*RECORD),
                        'frame size')
                data = src.read(length)
                require(len(data) == length, 'truncated patch')
                raw = codec.decode(data, records)
                digest.update(raw)
                for off in range(0,len(raw),RECORD):
                    i, = struct.unpack_from('>I', raw, off)
                    require(last < i < size//BLOCK, 'page order/range')
                    if i != last+1:
                        dst.seek(i*BLOCK)
                    dst.write(raw[off+4:off+RECORD])
                    count += 1
                    last = i
            require(not src.read(1) and count == meta['blocks']
                    and digest.hexdigest() == meta['patch_sha256'], 'raw patch pin')
            dst.flush()
            os.fsync(dst.fileno())
        require(sha(stage) == expected['db_sha256'], 'restored database pin')
        if inspect is not None:
            require(inspect(base,stage,expected['factor']) == expected, 'restored structure')
        settled(base)
        require(sha(base) == meta['base_sha256'] and sha(path) == meta['stored_sha256'],
                'base/patch changed')
        os.link(stage, dest)
    return expected['db_sha256']


def inspector(root):
    """Reuse unchanged I68 chain, prefix, clock, totals and SQLite checks."""
    from resume import PINS
    source = root/'I68/checkpoint.py'
    require(sha(source) == '8d42cbac3d41e5c123edad3b6ac7016abdab6588ff83e5cb497934f6c75f93ea',
            'I68 inspector pin')
    fn = runpy.run_path(str(source))['inspect']
    fn.__globals__.update(PARENTS={f:p[0] for f,p in PINS.items()},
                          PARENT_HEADS={f:p[2] for f,p in PINS.items()})
    return fn


def process(op, root, folder, f, world):
    inspect = inspector(root)
    base = root/'I70'/f'f{f}.sqlite'
    dest = world/f'f{f}.sqlite'
    d = folder/f'f{f}'
    patch, meta, info = d/'pages.zst', d/'delta.json', d/'structural.json'
    if op == 'pack':
        d.mkdir(parents=True, exist_ok=False)
        record = inspect(base, dest, f)
        stats = pack(base, dest, patch)
        require(stats['target_sha256'] == record['db_sha256'], 'changed during packing')
        for name, obj in ((meta,stats),(info,record)):
            with name.open('x') as w:
                w.write(json.dumps(obj, sort_keys=True, indent=2)+'\n')
        return record
    require(op == 'restore', 'action')
    record = json.loads(info.read_text())
    require(record['factor'] == f, 'wrong factor')
    restore(base, patch, json.loads(meta.read_text()), record, dest, inspect)
    return record


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('op', choices=('pack','restore'))
    cli.add_argument('root', type=Path)
    cli.add_argument('folder', type=Path)
    cli.add_argument('factor', type=int, choices=(2,4))
    cli.add_argument('world', type=Path)
    a = cli.parse_args()
    print(json.dumps(process(a.op,a.root.resolve(),a.folder,a.factor,a.world), sort_keys=True))
