"""Executable M1 candidate world loop. Input is a user-supplied manifest."""
import argparse,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from contextlib import ExitStack
from src.m1_world_runtime import validate_manifest,open_world,cursor,run
from src.r02_epoch_ledger import token


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('init','run'))
    p.add_argument('--manifest',required=True,type=Path)
    p.add_argument('--db',required=True,type=Path)
    p.add_argument('--resume',type=Path)
    p.add_argument('--recover',action='store_true')
    p.add_argument('--reuse-verified-prefix',action='store_true',help='opt-in in-process rehash of previously physically replayed rows; fresh process starts full replay')
    p.add_argument('--max-events',type=int,default=32)
    a=p.parse_args();plan=validate_manifest(json.loads(a.manifest.read_text()))
    if a.action=='init':
        if a.db.exists() or a.resume or a.recover:p.error('init requires a new DB')
    elif not a.db.is_file() or a.resume is None:p.error('run requires an existing DB and acknowledged cursor')
    l=open_world(a.db,plan,reuse_prefix=a.reuse_verified_prefix)
    try:
        if a.action=='init':
            out=dict(status='INITIALIZED',cursor=cursor(plan,token(l.genesis())))
        else:
            saved=json.loads(a.resume.read_text())['cursor']
            with ExitStack() as stack:
                workers={name:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for name in (('A','B','native') if plan.get('fixed_native_exchange') else ('A','B'))}
                out=run(l,plan,saved,workers,max_events=a.max_events,recover=a.recover)
        print(json.dumps(out,sort_keys=True))
    finally:l.close()


if __name__=='__main__':main()
