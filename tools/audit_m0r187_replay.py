"""Split M74 replay and strict aggregation; never write historical files."""
import argparse,json,tempfile
from pathlib import Path
from src.m0 import canonical
from tools.experiment_m0r74_bundle import archived,run
from tools.audit_m0r177_regression import audit,sha
MODES=('none','fixed','moving')
OLD=Path('evidence/M0R74-bundle-raw.json')
EXPECTED='03709197a451b3ad0f2edfc0288d80c238d75566bc45881350d6f6779c9e61aa'
def original():
    raw=OLD.read_bytes()
    if sha(raw)!=EXPECTED: raise ValueError('historical raw hash differs')
    return raw,json.loads(raw)
def exact(a,b):
    if canonical(a)!=canonical(b): raise ValueError('segment differs')
def segment(mode):
    _,old=original()
    if mode=='archive':
        result=archived(); expected=old['archive']
    elif mode in MODES:
        with tempfile.TemporaryDirectory() as d: result=run(d,mode)
        expected=old['runs'][mode]
    else: raise ValueError('unknown segment')
    exact(result,expected)
    return result
def assemble(parts,old):
    if set(parts)!=set(MODES)|{'archive'}: raise ValueError('wrong segment set')
    exact(parts['archive'],old['archive'])
    for m in MODES: exact(parts[m],old['runs'][m])
    runs={m:parts[m] for m in MODES}
    exact(runs['none']['authority'],runs['fixed']['authority']); exact(runs['none']['authority'],runs['moving']['authority']); exact(runs['fixed']['display'],runs['moving']['display'])
    return dict(old,archive=parts['archive'],runs=runs)
def aggregate(directory):
    raw,old=original(); parts={m:json.loads((directory/(m+'.json')).read_bytes()) for m in ('archive',*MODES)}
    result=assemble(parts,old); rebuilt=(canonical(result)+'\n').encode()
    if rebuilt!=raw: raise ValueError('aggregate bytes differ')
    a=audit(Path('.'),Path('evidence'))
    return dict(scope='M74_SPLIT_REPLAY_RECOVERED_NOT_FORMAL_ADMISSION',original_sha256=sha(raw),rebuilt_sha256=sha(rebuilt),segments={m:sha((directory/(m+'.json')).read_bytes()) for m in parts},worlds=3,authority_versions=[q['version'] for q in result['runs']['none']['authority']['observations']],camera_views={m:len(result['runs'][m]['camera_views']) for m in MODES},historical_timeout_retained=True,formal_registers=a['registers'],full_suite=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('archive',*MODES,'aggregate'));p.add_argument('--directory',type=Path,required=True);a=p.parse_args()
    if a.mode=='aggregate': print(canonical(aggregate(a.directory)))
    else: print(canonical(segment(a.mode)))
