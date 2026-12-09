import pathlib,sys,tempfile,json
sys.path.insert(0,str(pathlib.Path.cwd()))
from src import m0_v19 as r,core_recovery_audit as a
from tools.experiment_m0r01 import commands
from src.m0 import digest
with tempfile.TemporaryDirectory() as root:
    w=r.World(pathlib.Path(root)/'world.db');rows=[]
    try:
        for actor,p,g in commands():
            rec=w.execute(actor,p,g);rows.append(dict(key=p['key'],receipt_hash=digest(rec),state_hash=digest(w.snapshot())))
        w.checkpoint();print(json.dumps(dict(events=rows,final_hashes=a.fingerprints(w)),indent=2))
    finally:w.close()
