# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""Offline recovery. First authenticate this file and restore_amr.py externally."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from restore_amr import sha,check,unpack,require


def restore_set(src,a,dest):
    name = a['name']
    require(name==Path(name).name and name.endswith('.zip'),'archive name')
    if not a['parts']:
        require(a['size_bytes']<20_000_000,'single-file cap')
        unpack(src/name,a,dest)
        return
    require({p.name for p in src.glob(name+'.part*')}=={b['name'] for b in a['parts']},'part set')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        target = Path(tmp)/name
        with target.open('xb') as dst:
            for i,b in enumerate(a['parts'],1):
                require(b['order']==i and b['name']==name+f'.part{i:03}'
                        and 0<b['size_bytes']<=19_000_000,'order or cap')
                p = src/b['name']
                check(p,b)
                with p.open('rb') as f:
                    shutil.copyfileobj(f,dst,1024*1024)
        unpack(target,a,dest)


def recover_world(src,a,dest,*,database='front.sqlite'):
    require(database in ('front.sqlite','basin.sqlite'),'database kind')
    restore_set(src,a,dest)
    root = dest/'world'
    check(root/'writer.json',a['writer'])
    w = json.loads((root/'writer.json').read_bytes())
    require(w==a['world'] and w['db_bytes']==a['database']['size_bytes']
            and w['db_sha256']==a['database']['sha256'],'writer')
    path = root/database
    # Never overwrite an existing database or publish half-decoded files.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        p = Path(tmp)/path.name
        with p.open('xb') as dst, subprocess.Popen(
                ['zstd','-q','-d','-c','--',str(root/(database+'.zst'))],
                stdout=subprocess.PIPE) as proc:
            try:
                left = w['db_bytes']
                while left:
                    buf = proc.stdout.read(min(2**20,left))
                    require(buf,'short world')
                    dst.write(buf)
                    left -= len(buf)
                require(not proc.stdout.read(1) and proc.wait()==0,'zstd size or frame')
                dst.flush()
                os.fsync(dst.fileno())
            finally:
                if proc.poll() is None:
                    proc.kill()
        check(p,a['database'])
        with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            require(db.execute('pragma integrity_check').fetchall()==[('ok',)] and
                    not db.execute('pragma foreign_key_check').fetchall(),'SQLite')
            seq,h,raw = db.execute('select seq,hash,body from epoch_events order by seq desc limit 1').fetchone()
            b = json.loads(raw)
            ready = (b['state']['pending'] is False if database=='front.sqlite' else
                     b['epoch']==0 and b['state']['model']==w['model'] and
                     b['state']['context']==w['context'])
            require(ready and [seq,b['epoch'],b['tick'],h]==w['head'] and
                    b['seq']==seq and b['tick']==b['state']['tick'] and
                    hashlib.sha256(raw.encode()).hexdigest()==h and
                    db.execute('select count(*),min(seq),max(seq) from epoch_events').fetchone()
                    ==(seq+1,0,seq),'terminal or coverage')
        os.link(p,path)
    check(path,a['database'])


def run(src,trusted,dest,inputs):
    manifest = src/'M1_I73_Front_manifest.json'
    require(sha(manifest)==trusted,'external manifest')
    doc = json.loads(manifest.read_bytes())
    require(doc['format']=='i73-front-full-v1' and not os.path.lexists(dest)
            and dest.parent.is_dir(),'fresh destination')
    require(shutil.which('zstd') is not None,'install pinned zstd offline')
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'stage'
        restore_set(src,doc['runtime'],stage)
        base = stage/'files'
        base.mkdir()
        for n in ('I33','I62','I65'):
            p = inputs/(n+'.zip')
            a = doc['dependencies'][n]
            check(p,a)
            shutil.copyfile(p,base/p.name)
            unpack(base/p.name,a,stage/'root'/n)
        require(set(doc['worlds'])=={'1','2','4'},'required worlds')
        for f in ('1','2','4'):
            a = doc['worlds'][f]
            require(a['world']['factor']==int(f),'world resolution')
            recover_world(src,a,stage/('f'+f))
        require(not os.path.lexists(dest),'destination changed')
        os.rename(stage,dest)
    print('Restored bytes, SQLite and terminal metadata only. Replay each world separately.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('parts',type=Path)
    p.add_argument('manifest_sha256')
    p.add_argument('new_destination',type=Path)
    p.add_argument('input_zips',type=Path)
    a = p.parse_args()
    run(a.parts,a.manifest_sha256,a.new_destination,a.input_zips)
