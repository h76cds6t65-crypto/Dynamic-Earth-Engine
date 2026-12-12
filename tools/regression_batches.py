"""Local, explicit resume of trusted immutable unittest snapshots. See M197."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from importlib.metadata import distributions
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import uuid
from tools.audit_m0r177_regression import completed_log

ENV = dict(PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join(('.', 'tests')),
           OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS='1')


def digest(b):
    return sha256(b).hexdigest()


def dump(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()


def fingerprint(root):
    """Content identity for a trusted frozen tree. Excludes only Python bytecode and Git."""
    files = []
    for p in sorted(root.rglob('*')):
        name = p.relative_to(root)
        if '.git' in name.parts or '__pycache__' in name.parts:
            continue
        if p.is_symlink():
            raise ValueError('use a regular-file snapshot')
        if p.is_file():
            with p.open('rb') as f:
                h = sha256()
                for block in iter(lambda:f.read(1024*1024),b''):
                    h.update(block)
            files.append((name.as_posix(),h.hexdigest()))
    packages = sorted((d.metadata.get('Name',''),d.version) for d in distributions())
    return digest(dump([files,sys.version,platform.system(),platform.machine(),ENV,packages]))


def checked(log, record, pin, module):
    if record['module'] != module or record['input'] != pin or record['exit'] != 0:
        raise ValueError('failed or foreign record')
    if digest(log) != record['log_sha256']:
        raise ValueError('changed log')
    ids,_ = completed_log(log.decode())
    if ids != record['ids'] or any(not i.startswith(module+'.') for i in ids):
        raise ValueError('test identity')
    return ids


def previous(folder, pin, module):
    for path in sorted(folder.glob(module+'.*.json')):
        try:
            rec = json.loads(path.read_bytes())
            if (not isinstance(rec,dict) or rec.get('status') != 'PASS'
                    or rec.get('log') != path.with_suffix('.log').name):
                continue
            checked(path.with_suffix('.log').read_bytes(),rec,pin,module)
            return rec
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return None


def _save(path, data):
    tmp = path.with_suffix(path.suffix+'.part')
    with tmp.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def run_one(root, folder, pin, module, resume):
    if resume:
        prior = previous(folder, pin, module)
        if prior is not None:
            return prior, True
    stem = module+'.'+uuid.uuid4().hex
    path = folder/(stem+'.log')
    cmd = [sys.executable, '-B', '-m', 'unittest', '-v', module]
    start = time.perf_counter_ns()
    result = subprocess.run(cmd, cwd=root, env={**os.environ,**ENV}, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    elapsed = time.perf_counter_ns()-start
    raw = result.stdout
    rec = dict(module=module, input=pin, exit=result.returncode, wall_ns=elapsed,
               command=['python',*cmd[1:]], log=path.name, log_sha256=digest(raw), ids=[])
    try:
        rec['ids'] = completed_log(raw.decode())[0]
        checked(raw,rec,pin,module)
        rec['status'] = 'PASS'
    except ValueError:
        rec['ids'] = []
        rec['status'] = 'IMPORT_BLOCKED' if b'ModuleNotFoundError:' in raw else 'INCOMPLETE_OR_FAILED'
    _save(path,raw)
    _save(folder/(stem+'.json'),dump(rec))
    return rec, False


def run(root, folder, modules, workers=1, resume=False):
    root,folder = root.resolve(),folder.resolve()
    if folder == root or root in folder.parents:
        raise ValueError('output must be outside the frozen source')
    if not 1 <= workers <= 8 or not modules or len(set(modules)) != len(modules):
        raise ValueError('empty, duplicate modules or worker limit')
    if not all(re.fullmatch('test_[a-zA-Z0-9_]+',m) and (root/'tests'/(m+'.py')).is_file()
               for m in modules):
        raise ValueError('module roster')
    folder.mkdir(exist_ok=True,parents=True)
    start = time.perf_counter_ns()
    pin = fingerprint(root)
    results, reused = {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_one,root,folder,pin,m,resume) for m in modules]
        for f in as_completed(futures):
            record, old = f.result()
            results[record['module']] = record
            if old:
                reused.append(record['module'])
    if fingerprint(root) != pin:
        raise ValueError('snapshot changed; discard this attempt directory')
    ids = []
    for m,r in sorted(results.items()):
        if r['status'] == 'PASS':
            ids += checked((folder/r['log']).read_bytes(),r,pin,m)
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate identity')
    return dict(input=pin, workers=workers, wall_ns=time.perf_counter_ns()-start,
                modules=results,reused=sorted(reused),passed=len(ids),identity_sha256=digest(dump(sorted(ids))),
                problems={m:r['status'] for m,r in results.items() if r['status']!='PASS'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('modules',nargs='*')
    parser.add_argument('--workers',type=int,default=1)
    parser.add_argument('--resume',action='store_true')
    a = parser.parse_args()
    root = Path.cwd()
    names = a.modules or sorted(p.stem for p in (root/'tests').glob('test_*.py'))
    result = run(root,a.out,names,a.workers,a.resume)
    print(dump(result).decode(),end='')
    return int(bool(result['problems']))


if __name__ == '__main__':
    sys.exit(main())
