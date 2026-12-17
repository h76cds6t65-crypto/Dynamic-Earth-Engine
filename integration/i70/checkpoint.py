"""Reuse I68 lossless checkpoint routines with the two qualified I68 parents."""
import runpy
from pathlib import Path
from resume_qualified import PINS
source=Path(__file__).resolve().parents[1]/'I68'/'checkpoint.py'
# Keep I68 implementation and replace only the parent anchors in its own namespace.
ns=runpy.run_path(str(source));pins={f:p[0] for f,p in PINS.items()};heads={f:p[2] for f,p in PINS.items()}
ns['inspect'].__globals__.update(PARENTS=pins,PARENT_HEADS=heads)
inspect=ns['inspect'];restore=ns['restore'];sha=ns['sha'];need=ns['need']
if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True);q=s.add_parser('inspect');q.add_argument('parent',type=Path);q.add_argument('out',type=Path);q.add_argument('factor',type=int,choices=(2,4));q=s.add_parser('restore')
    for k in ('parent','patch','meta','expected','out'):q.add_argument(k,type=Path)
    a=p.parse_args();print(json.dumps(inspect(a.parent,a.out,a.factor) if a.op=='inspect' else restore(a.parent,a.patch,a.meta,a.expected,a.out),sort_keys=True,indent=2))
