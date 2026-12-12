"""Optional read-only follow-up to regression_batches. Never edits a resume cache.

Run on the same trusted source and interpreter. Successful M197 logs are
rechecked. Only unresolved modules run again in separate processes. Keep the
original warnings, exits and all repeated failures. Fail closed on disagreement.
"""
import argparse
import json
from pathlib import Path
import os
import re
import subprocess
import sys
import unittest

from tools.regression_batches import ENV, checked, digest, dump, fingerprint


class Records(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.rows=[]

    def addSuccess(self,test):
        self.rows.append([test.id(),'ok'])
        super().addSuccess(test)

    def addFailure(self,test,err):
        self.rows.append([test.id(),'FAIL'])
        super().addFailure(test,err)


def repeat(module,dest):
    suite=unittest.defaultTestLoader.loadTestsFromName(module)
    result=unittest.TextTestRunner(verbosity=2,resultclass=Records).run(suite)
    if (not result.testsRun or len(result.rows)!=result.testsRun or result.errors or
            result.skipped or result.unexpectedSuccesses or result.expectedFailures):
        raise ValueError('incomplete, skipped, errored or unsupported module')
    with dest.open('xb') as f:
        f.write(dump(result.rows))
    return int(not result.wasSuccessful())


def reconcile(raw,module,original_exit,repeat_exit,rows):
    """A warning may split an identity and 'ok'. Never promote an unknown exit."""
    if (not rows or original_exit not in (0,1) or original_exit!=repeat_exit
            or any(x not in ('ok','FAIL') for _,x in rows)):
        raise ValueError('inconsistent run status')
    ids=[name for name,_ in rows]
    text=raw.decode()
    starts=re.findall(r'^(\w+) \(([\w.]+)\) \.\.\. ',text,re.M)
    if (len(ids)!=len(set(ids)) or [name for _,name in starts]!=ids or
            any(not name.startswith(module+'.') or name.rsplit('.',1)[-1]!=method
                for method,name in starts)):
        raise ValueError('identity mismatch')
    if re.findall(r'^Ran (\d+) tests? in [0-9.]+s$',text,re.M)!=[str(len(rows))]:
        raise ValueError('missing end of module')
    failures=[name for name,status in rows if status=='FAIL']
    summary=f'FAILED (failures={len(failures)})' if failures else 'OK'
    if (bool(failures)!=bool(original_exit) or not text.rstrip().endswith('\n'+summary) or
            re.findall(r'^FAIL: \w+ \(([\w.]+)\)$',text,re.M)!=failures):
        raise ValueError('changed failures')
    return dict(rows)


def audit(report,folder,out,root):
    root=root.resolve()
    pin=fingerprint(root)
    data=json.loads(report.read_bytes())
    modules=data['modules']
    if pin!=data['input'] or set(modules)!={p.stem for p in (root/'tests').glob('test_*.py')}:
        raise ValueError('not the original full snapshot')
    if out.resolve().is_relative_to(root):
        raise ValueError('output must be outside source')
    out.mkdir(parents=True,exist_ok=False)
    results={}
    reruns={}
    original=[]
    for m,r in sorted(modules.items()):
        if (not re.fullmatch(r'test_[A-Za-z0-9_]+',m) or
                not re.fullmatch(re.escape(m)+r'\.[0-9a-f]{32}\.log',r['log'])):
            raise ValueError('file identity')
        path=folder/r['log']
        raw=path.read_bytes()
        if (json.loads(path.with_suffix('.json').read_bytes())!=r or
                r['input']!=pin or r['module']!=m or digest(raw)!=r['log_sha256']):
            raise ValueError('changed record')
        if r['status']=='PASS':
            ids=checked(raw,r,pin,m)
            original.extend(ids)
            results.update(dict.fromkeys(ids,'ok'))
            continue
        dest=(out/(m+'.json')).resolve()
        proc=subprocess.run([sys.executable,'-B','-m','tools.audit_batch_results',
                             '--repeat',m,str(dest)],cwd=root,env={**os.environ,**ENV},
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
        (out/(m+'.log')).write_bytes(proc.stdout)
        rows=json.loads(dest.read_bytes())
        got=reconcile(raw,m,r['exit'],proc.returncode,rows)
        results.update(got)
        reruns[m]=dict(tests=len(got),exit=proc.returncode,raw_sha256=digest(raw),
                       log_sha256=digest(proc.stdout),rows_sha256=digest(dest.read_bytes()))
    if (set(reruns)!=set(data['problems']) or len(original)!=data['passed'] or
            digest(dump(sorted(original)))!=data['identity_sha256'] or fingerprint(root)!=pin):
        raise ValueError('source or roster disagreement')
    failed=sorted(i for i,status in results.items() if status=='FAIL')
    (out/'identities.json').write_bytes(dump(results))
    return dict(input=pin,modules=len(modules),complete_module_passes=len(original),
                total=len(results),passed=len(results)-len(failed),failures=failed,
                reruns=reruns,identities_sha256=digest(dump(results)),full_suite_pass=not failed)


if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--repeat':
        sys.exit(repeat(sys.argv[2],Path(sys.argv[3])))
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('report','folder','out'):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    result=audit(args.report,args.folder,args.out,Path.cwd())
    sys.stdout.buffer.write(dump(result))
    sys.exit(int(not result['full_suite_pass']))
