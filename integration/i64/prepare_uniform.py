"""Derive an opt-in I58 uniform control from pinned source; no edits to ancestors."""
import argparse, hashlib
from pathlib import Path
PARENT='840c6bf2b35b0374dd6df17d9c57a740c61896d0'

def build(parent, output):
    raw=parent.read_bytes()
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=PARENT:raise ValueError('I58 source pin')
    text=raw.decode('utf-8')
    edits=[("MODEL='i58-coast-bounded-solid-momentum-v1'", "from src.e018_subcycle import uniform_bed_diagnostic\n\nMODEL='i64-coast-bounded-uniform-control-v1'"),
           ('y,log=subcycle_bed(mesh,x,step,1,tuple(g[0] for g in geom),ratio=1)', 'bed=tuple(g[0] for g in geom)\n        if any(\'/t\' in k for k in mesh.keys):\n            y,log=subcycle_bed(mesh,x,step,1,bed,ratio=1)\n        else:\n            y,log=uniform_bed_diagnostic(mesh,x,step,1,bed)')]
    for old,new in edits:
        if text.count(old)!=1:raise ValueError('source transformation mismatch')
        text=text.replace(old,new)
    # Keep original class name in a separate generated module. Distinct MODEL/context.
    compile(text,str(output),'exec')
    with output.open('x',encoding='utf-8',newline='') as f:f.write(text)
    return hashlib.sha256(output.read_bytes()).hexdigest()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(build(a.parent,a.output))
