"""Full physical reopen of an unchanged private copy, same-host validation."""
import hashlib,json,sys,time,shutil,tempfile
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import digest
from m1_coast_transport import Transport
p=Path(sys.argv[1]);f=int(sys.argv[2]);before=hashlib.sha256(p.read_bytes()).hexdigest();t=time.monotonic()
with tempfile.TemporaryDirectory() as td:
    copy=Path(td)/p.name;shutil.copyfile(p,copy)
    with Transport():
        w=d.World(copy,f)
        try:s=w.snapshot();chain=w.row()[1]
        finally:w.close()
    assert hashlib.sha256(p.read_bytes()).hexdigest()==before
print(json.dumps(dict(factor=f,tick=s['tick'],state_hash=digest(s),chain=chain,source_sha256=before,source_unchanged=True,wall_s=time.monotonic()-t,scope='full same-host physical reopen; independent host NOT_RUN'),sort_keys=True))
