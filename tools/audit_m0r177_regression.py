"""Read-only selected-regression evidence audit. Not a formal E/PLAY runner."""
import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

MODULES = ('164_biomass','163_aquifer_river','162_runoff','160_water','159_domain','156_biomass','142_soil_nutrient')
REGISTERS = {'64_Unified_Validation_Register.csv': ('id','execution_status',331),
             '75_Draft_Validation_Trace.csv': ('draft_id','status',88),
             '76_v0.11_Validation_Families.csv': ('id','status',31),
             '77_Independent_Playtest_Register.csv': ('id','status',13)}
OK_LINE = re.compile(r'^([^ ]+) \(([^)]+)\) \.\.\. ok$', re.M)
RUN_LINE = re.compile(r'^Ran (\d+) tests? in ([0-9.]+)s$', re.M)


def completed_log(text):
    ids = [qual for method, qual in OK_LINE.findall(text) if qual.rsplit('.',1)[-1] == method]
    counts = RUN_LINE.findall(text)
    if len(counts) != 1 or not text.rstrip().endswith('\nOK'):
        raise ValueError('not a complete successful log')
    n, secs = counts[0]
    if int(n) != len(ids) or len(set(ids)) != len(ids) or not ids:
        raise ValueError('count, identity, or duplicate mismatch')
    return ids, secs


def coverage(expected, observed, *, indexed=True):
    if indexed:
        return len(expected)==len(set(expected)) and len(observed)==len(set(observed)) and set(expected)==set(observed)
    a,b=sorted(expected),sorted(observed)
    return a==b and all(x!=y for x,y in zip(a,a[1:]))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audit(root, logs):
    historical=(root/'evidence/m0r164-initial-tests.log').read_bytes()
    prior, _=completed_log(historical.decode())
    if len(prior)!=43:
        raise ValueError('historical selected scope differs')
    batches=[]; observed=[]
    for mod in MODULES:
        p=logs/f'm0r177-{mod}.log'; raw=p.read_bytes(); ids,secs=completed_log(raw.decode())
        if not all(i.startswith(f'test_m0r{mod}.') for i in ids):
            raise ValueError('foreign test module')
        batches.append(dict(module=mod,tests=ids,seconds=secs,sha256=sha(raw)))
        observed.extend(ids)
    if not coverage(prior,observed) or not coverage(prior,observed,indexed=False):
        raise ValueError('selected scope mismatch')
    registers={}
    with zipfile.ZipFile(root/'guidance/Dynamic_Earth_Engine_v0.11.zip') as z:
        for name,(idcol,statuscol,count) in REGISTERS.items():
            raw=(root/'validation/v0.11'/name).read_bytes()
            if raw!=z.read('Dynamic_Earth_Engine_v0.11/'+name):
                raise ValueError('register differs from original '+name)
            rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
            ids=[r[idcol] for r in rows]; counts=Counter(r[statuscol] for r in rows)
            if len(rows)!=count or len(set(ids))!=count or counts!={'NOT_RUN':count}:
                raise ValueError('register IDs/status mismatch '+name)
            registers[name]=dict(count=count,status=dict(counts),sha256=sha(raw))
    interrupted=(root/'evidence/m0r164-interrupted-tests.log').read_bytes()
    try:
        completed_log(interrupted.decode())
    except ValueError:
        pass
    else:
        raise ValueError('historical interrupted log unexpectedly complete')
    return dict(scope='SELECTED_REGRESSION_RECOVERED_NOT_FORMAL_ADMISSION', selected_passed=len(observed),full_suite=False,batches=batches,registers=registers,original_log_sha256=sha(historical),interrupted_log_sha256=sha(interrupted),historical_interruption_retained=True,original_v011_sha256=sha((root/'guidance/Dynamic_Earth_Engine_v0.11.zip').read_bytes()))


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=Path('.')); p.add_argument('--logs',type=Path,required=True); args=p.parse_args()
    print(json.dumps(audit(args.root,args.logs),ensure_ascii=False,sort_keys=True,indent=2))
