"""Build and immediately byte-restore a pinned continuation delta."""
import argparse,json,tempfile
from pathlib import Path
from checkpoint import inspect,restore,sha,need
from m1_coast_page_delta import pack

def build(parent,target,f,out):
    out.mkdir(exist_ok=False)
    result=inspect(parent,target,f)
    (out/'structural.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    base=parent.read_bytes();data=target.read_bytes();pages,count=pack(base,data);del base,data
    p=out/'pages.bin';p.write_bytes(pages);del pages
    m=dict(base_bytes=parent.stat().st_size,base_sha256=result['parent_sha256'],target_bytes=result['db_bytes'],target_sha256=result['db_sha256'],blocks=count,patch_sha256=sha(p))
    meta=out/'delta.json';meta.write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        dst=Path(tmp)/'restored.sqlite';e=restore(parent,p,meta,out/'structural.json',dst)
        need(e==result and sha(dst)==sha(target),'restored target pin')
    return dict(factor=f,delta=m,restored_exact=True,scope=result['scope'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('target',type=Path);p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(build(a.parent,a.target,a.factor,a.out),indent=2,sort_keys=True))
