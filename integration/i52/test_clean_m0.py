"""Clean staging, fresh processes, missing/tampered dependencies and secret canary."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
runner = Path(__file__).with_name('clean_m0.py').resolve()


def call(path, code):
    env = {'PATH': os.defpath, 'LC07_SECRET_CANARY': 'NOT_FOR_DIAGNOSTIC_9317'}
    proc = subprocess.run([sys.executable,'-I','-S','-B',str(runner),str(path)], env=env,
                          cwd=path.parent, capture_output=True, text=True, timeout=30)
    assert proc.returncode == code, (proc.returncode,proc.stdout,proc.stderr)
    assert 'NOT_FOR_DIAGNOSTIC_9317' not in proc.stdout+proc.stderr
    assert not proc.stderr, proc.stderr
    return json.loads(proc.stdout)


with tempfile.TemporaryDirectory(prefix='lc07-tests-') as t:
    t=Path(t)
    results=[]
    for k in ('a','b'):
        target=t/k/'positive';target.parent.mkdir()
        shutil.copytree(root,target)
        shutil.copyfile(root.parent/'SHA256_MANIFEST.json',target.parent/'SHA256_MANIFEST.json')
        results.append(call(target,0))
    a,b=results
    assert a['status']==b['status']=='PASS_BOUNDED_LOCAL'
    assert {k:v for k,v in a.items() if k not in ('wall_seconds','rss_kib')} == {k:v for k,v in b.items() if k not in ('wall_seconds','rss_kib')}
    module=target/'src/m0_v19.py';raw=module.read_bytes();module.unlink()
    missing=call(target,2);assert missing['reason']=='MISSING_PINNED_SOURCE:positive/src/m0_v19.py'
    module.write_bytes(raw+b'\n# tamper\n')
    tampered=call(target,2);assert tampered['reason']=='MISMATCH_PINNED_SOURCE:positive/src/m0_v19.py'
    module.write_bytes(raw);(target/'src/unexpected.py').write_text('# unexpected\n')
    extra=call(target,2);assert extra['reason']=='UNEXPECTED_SOURCE_INVENTORY'
    print(json.dumps(dict(positive=results,negative=[missing,tampered,extra],secret_canary='PASS',fresh_processes=2),indent=2,sort_keys=True))
