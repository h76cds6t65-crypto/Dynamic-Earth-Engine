"""Original I65 serial verifier with the I73 factory, on a private copy."""
import argparse
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from compact import Compact, MODEL
from growth_probe import settled
from parallel_replay import model_args
from resume import environment, need, sha
from run_uniform import verify


def serial(root,folder,f):
    environment()
    a = model_args(root,f)
    m = Compact(root,f)
    w = json.loads((folder/f'writer{f}.json').read_text())
    src = folder/f'f{f}.sqlite'
    settled(src)
    need(w['factor']==f and w['model']==MODEL and w['context']==m.context
         and w['origin']==list(m.origin) and w['head'][2]==a.target
         and w['status']=='WRITTEN_PENDING_REPLAY' and src.stat().st_size==w['db_bytes']
         and sha(src)==w['db_sha256'],'candidate identity')
    with TemporaryDirectory() as d:
        a.output = Path(d)/'verification.sqlite'
        shutil.copyfile(src,a.output)
        need(sha(a.output)==w['db_sha256'],'copy pin')
        r = verify(a,m,tuple(w['head']))
    settled(src)
    need(sha(src)==r['db_sha256']==w['db_sha256'],'archive pin')
    r.update(factor=f,model=MODEL,context=m.context,
             scope='original I65 serial verify with Compact model, no accelerated writer')
    return r


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4))
    a = p.parse_args()
    print(json.dumps(serial(Path(os.environ['M1_ROOT']).resolve(),a.folder.resolve(),a.factor),
                     indent=2,sort_keys=True))
