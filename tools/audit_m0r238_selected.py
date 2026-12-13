"""Read-only reconciliation of frozen, selected, ordinary unittest -v logs.
No unsupported/skipped/error/subtest/timeout results are promoted. This is not
an authenticated log, full-suite evidence, or a scientific admission tool.
"""
import re
from pathlib import Path
from collections import Counter

ROSTER=tuple('test_m0r'+s for s in ('229_ellipsoid','230_shear','231_pockets','232_request','233_work','234_support','235_nitrogen','236_chain','237_recycle','218_integrated','223_common_time','225_snapshot','228_recovery'))+('test_m3c_admission','test_m0r_w03_2d','test_m0r_w04_ritter')
START=re.compile(r'^(\w+) \(([\w.]+)\) \.\.\. (ok|FAIL)$',re.M)
END=re.compile(r'^Ran (\d+) tests? in [0-9.]+s$',re.M)
FAIL=re.compile(r'^FAIL: (\w+) \(([\w.]+)\)$',re.M)


def module_record(module,raw,code,*,indexed=False):
    if type(code) is not int or code not in (0,1):raise ValueError('incomplete or invalid exit')
    rows=START.findall(raw); end=END.findall(raw); failure_headers=FAIL.findall(raw)
    if not rows or len(end)!=1 or int(end[0])!=len(rows):raise ValueError('missing or incomplete rows')
    ids=[n for _,n,_ in rows]
    if len(set(ids))!=len(ids) or any(not n.startswith(module+'.') or n.rsplit('.',1)[-1]!=m for m,n,_ in rows):raise ValueError('identity mismatch')
    failures=[(m,n) for m,n,s in rows if s=='FAIL']
    if indexed:
        counts=Counter(s for _,_,s in rows); failed=counts['FAIL']; passed=counts['ok']
    else:
        failed=sum(1 for _,_,s in rows if s=='FAIL');passed=sum(1 for _,_,s in rows if s=='ok')
    summary=f'FAILED (failures={failed})' if failed else 'OK'
    if bool(failed)!=bool(code) or raw.rstrip().splitlines()[-1]!=summary or failures!=failure_headers:raise ValueError('contradictory result')
    # Strict subset: exactly one final summary and no extra unsupported result lines.
    if len(re.findall(r'^(?:OK(?: \(.*\))?|FAILED \(.*\))$',raw,re.M))!=1 or len(re.findall(r'^\w+ \([\w.]+\) \.\.\. .*$',raw,re.M))!=len(rows):raise ValueError('unsupported or ambiguous result')
    return {'passed':passed,'failed':failed,'failures':[n for _,n in failures],'ids':ids}


def audit(records,*,indexed=False,roster=ROSTER):
    names=[m for m,_,_ in records]
    if len(set(names))!=len(names) or set(names)!=set(roster):raise ValueError('module roster mismatch')
    result={}
    if indexed:
        by_name={m:(raw,code) for m,raw,code in records}
        for m in roster:result[m]=module_record(m,*by_name[m],indexed=True)
    else:
        for m in roster:
            raw,code=next((raw,code) for name,raw,code in records if name==m)
            result[m]=module_record(m,raw,code)
    ids=[i for row in result.values() for i in row['ids']]
    if len(set(ids))!=len(ids):raise ValueError('duplicate global identity')
    return {'modules':result,'passed':sum(r['passed'] for r in result.values()),'failed':sum(r['failed'] for r in result.values()),'selected':len(ids),'full_suite':False}


def load_records(folder):
    folder=Path(folder)
    rows=[]
    for line in (folder/'exit_codes.txt').read_text().splitlines():
        module,code=line.split()
        if module not in ROSTER:raise ValueError('unexpected module')
        rows.append((module,(folder/(module+'.log')).read_text(),int(code)))
    return rows
