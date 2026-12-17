"""Reproduce the staged I47 regression and three fail-closed source controls."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from prepare import prepare, sha, PINS, BASE, CARBON


def main(checkout, base, carbon):
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='i53-regression-') as t:
        t=Path(t); local=t/'checkout'; dest=t/'prepared'
        for name in PINS:
            if int(name[1:3])>47: continue
            p=local/'integration'/name;p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(checkout/'integration'/name,p)
        result=prepare(local,base,carbon,dest,47)
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',PYTHONPATH=os.pathsep.join(str(dest/p) for p in ('overlay','base/positive','base/positive/tools')))
        proc=subprocess.run([sys.executable,'-B',str(dest/'overlay/tests/test_r02_integer_solid_remap.py')],cwd=t,env=env,text=True,capture_output=True,check=True,timeout=60)
        assert 'Ran 3 tests' in proc.stderr and 'REAL_REMAP 15 22 15 carbon_ng 2357142857130 residual_ng 0' in proc.stdout
        src=local/'integration/i47/src/r02_integer_solid_remap.py';raw=src.read_bytes();bad=t/'rejected'
        negative=[]
        for label,mut,expected in [('tampered',lambda:src.write_bytes(raw+b'\n'),'source blob mismatch'),('missing',src.unlink,'missing source')]:
            mut()
            try: prepare(local,base,carbon,bad,47)
            except ValueError as e:
                assert expected in str(e) and not bad.exists();negative.append(label)
            else: raise AssertionError(label)
            src.write_bytes(raw)
        try: prepare(local,base,carbon,dest,47)
        except ValueError as e:
            assert 'destination already exists' in str(e);negative.append('existing_destination')
        else: raise AssertionError('existing_destination')
        assert sha(base)==BASE and sha(carbon)==CARBON
        print(json.dumps(dict(stage=result,physics_regression_stdout=proc.stdout,physics_regression_stderr=proc.stderr,negative_controls=negative,archive_bytes_unchanged=True,wall_seconds=time.monotonic()-start,formal='NOT_ADMITTED'),sort_keys=True))


if __name__=='__main__': main(*map(Path,sys.argv[1:]))
