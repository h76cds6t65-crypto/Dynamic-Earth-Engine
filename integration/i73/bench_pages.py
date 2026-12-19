"""Measure memory for the exact same historical I66 restore and verification."""
import argparse
import json
import os
from pathlib import Path
import resource
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from bench import io, summarize
from legacy_pages import apply, digest, require


def pair(root,mode):
    d = root/'I66'
    src = root/'I65/f1_resume.sqlite'
    mod = runpy.run_path(str(d/'restore_coarse.py'))
    patch,meta,result = d/'coarse_pages.bin',d/'delta.json',d/'f1_result.json'
    expected = json.loads(result.read_text())
    samples = []
    for run in ('cold','warm'):
        with TemporaryDirectory() as td:
            dst = Path(td)/'restored.sqlite'
            before = io()
            t = perf_counter()
            if mode=='original':
                mod['restore'](src,patch,meta,result,dst)
            elif mode=='stream':
                apply(src,patch,json.loads(meta.read_text()),json.loads(result.read_text()),dst,mod['verify'])
            else:
                raise ValueError('mode')
            seconds = perf_counter()-t
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            after = io()
            require(digest(dst)==expected['db_sha256'] and dst.stat().st_size==expected['db_bytes'],
                    'output mismatch')
            samples.append(dict(run=run,s=seconds,rss_KiB=rss,io={k:after[k]-before[k] for k in before}))
    return dict(factor=1,seq=expected['head'][0],body_bytes=expected['db_bytes'],mode=mode,
                complete_db_exact=True,samples=samples)


def bench():
    data = []
    for i in range(5):
        modes = ['original','stream']
        for mode in (modes if i%2==0 else reversed(modes)):
            r = subprocess.check_output([sys.executable,__file__,'--pair',mode],text=True)
            data.append(dict(json.loads(r),replicate=i+1))
    return dict(scope='I66 whole cold or warm restoration including structural audit, no physics. '
                      'body_bytes is the complete output file size. Parent-process RSS in KiB.',
                results=summarize(data),samples=data)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--pair',choices=['original','stream'])
    args = cli.parse_args()
    print(json.dumps(pair(Path(os.environ['M1_ROOT']).resolve(),args.pair) if args.pair else bench()))
