"""Independent bounded zstd frames for lossless backups of closed I73 histories.

Requires externally authenticated metadata. Never replaces a DB, authorizes
a prefix, changes SQLite schemas or skips the original physics checks.
"""
import argparse
from contextlib import closing
import ctypes
import hashlib
import json
import os
from pathlib import Path
import tempfile

from growth_probe import digest, settled
from parallel_replay import ro
from stream_pages import Zstd, require

BLOCK = 8*1024**2
MAX = 4*1024**3
FORMAT = 'i73-zstd8-full-v1'


def inspect(path, record):
    settled(path)
    require(path.stat().st_size==record['db_bytes'] and digest(path)==record['db_sha256'],'database pin')
    with closing(ro(path)) as db:
        require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
                and not db.execute('PRAGMA foreign_key_check').fetchall(),'SQLite integrity')
        n,h,raw = db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq DESC LIMIT 1').fetchone()
        b = json.loads(raw)
        require(db.execute('SELECT count(*),min(seq),max(seq) FROM epoch_events').fetchone()==(n+1,0,n)
                and h==hashlib.sha256(raw.encode()).hexdigest()
                and record['head']==[n,b['epoch'],b['tick'],h] and n==b['seq']
                and record['context']==b['state']['context'] and record['model']==b['state']['model'],
                'terminal event')
    settled(path)


def pack(path, record, archive):
    inspect(path,record)
    require(0<record['db_bytes']<=MAX,'length')
    codec = Zstd()
    lib = codec.lib
    frames = []
    with path.open('rb') as src, archive.open('xb') as dst:
        while raw := src.read(BLOCK):
            cap = lib.ZSTD_compressBound(len(raw))
            buf = ctypes.create_string_buffer(cap)
            n = lib.ZSTD_compress(buf,cap,raw,len(raw),8)
            require(0<n<=cap and not lib.ZSTD_isError(n),'compress')
            frame = buf[:n]
            frames.append([n,hashlib.sha256(frame).hexdigest()])
            dst.write(frame)
        dst.flush()
        os.fsync(dst.fileno())
    settled(path)
    require(digest(path)==record['db_sha256'],'database changed')
    return dict(format=FORMAT,zstd_version=codec.version,block_bytes=BLOCK,frames=frames,
                stored_bytes=archive.stat().st_size,stored_sha256=digest(archive),
                **{k:record[k] for k in ('db_bytes','db_sha256','model','factor','context','head')})


def restore(archive,meta,dest):
    require(not os.path.lexists(dest) and dest.parent.is_dir()
            and not any(os.path.lexists(str(dest)+s) for s in ('-wal','-shm','-journal')),
            'fresh output required')
    require(meta['format']==FORMAT and meta['block_bytes']==BLOCK
            and type(meta['db_bytes']) is int and 0<meta['db_bytes']<=MAX
            and len(meta['frames'])==(meta['db_bytes']+BLOCK-1)//BLOCK
            and archive.stat().st_size==meta['stored_bytes']
            and digest(archive)==meta['stored_sha256'], 'framing or compression hash')
    codec = Zstd()
    lib = codec.lib
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        path = Path(d)/'candidate.sqlite'
        with archive.open('rb') as src, path.open('xb') as dst:
            for i,(n,want) in enumerate(meta['frames']):
                width = min(BLOCK,meta['db_bytes']-BLOCK*i)
                require(type(n) is int and 0<n<=lib.ZSTD_compressBound(width),'bounded frame')
                data = src.read(n)
                require(len(data)==n and hashlib.sha256(data).hexdigest()==want
                        and lib.ZSTD_findFrameCompressedSize(data,n)==n,'damaged frame')
                buf = ctypes.create_string_buffer(width)
                require(lib.ZSTD_decompress(buf,width,data,n)==width,'decompression')
                dst.write(buf.raw)
            require(not src.read(1),'trailing data')
            dst.flush()
            os.fsync(dst.fileno())
        inspect(path,meta)
        os.link(path,dest)
        fd = os.open(dest.parent,os.O_DIRECTORY|os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return meta['db_sha256']


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('pack','restore'))
    cli.add_argument('folder',type=Path)
    cli.add_argument('store',type=Path)
    cli.add_argument('factor',type=int,choices=(1,2,4))
    a = cli.parse_args()
    name = f'f{a.factor}'
    archive,meta = a.store/(name+'.zst'),a.store/(name+'.json')
    db = a.folder/(name+'.sqlite')
    if a.action=='pack':
        record = json.loads((a.folder/f'writer{a.factor}.json').read_text())
        require(record['factor']==a.factor and not meta.exists(),'fresh metadata')
        info = pack(db,record,archive)
        with meta.open('x') as out:
            json.dump(info,out,sort_keys=True,indent=2)
            out.write('\n')
        print(json.dumps(info['stored_sha256']))
    else:
        info = json.loads(meta.read_text())
        require(info['factor']==a.factor,'factor')
        print(restore(archive,info,db))
