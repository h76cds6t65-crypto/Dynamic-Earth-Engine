"""Read-only, version-pinned v0.11 admission audit, not a PASS authority."""
import csv
import hashlib
import io
import json
from pathlib import Path

SOURCES = {
    '64_Unified_Validation_Register.csv': '41a29935948314365e7278c13ce7c5a9d9a788f6472fedac03acd5e01eee6a54',
    '75_Draft_Validation_Trace.csv': '1958722da2b3012f890f19a3456e701b76e64de30049e72bc32172680c2c99ef',
    '76_v0.11_Validation_Families.csv': 'e24a1f2191ff140f8e8a47924d1f8036ac0c34e6ebb91a121e3cad128d1d4ed5',
    '77_Independent_Playtest_Register.csv': '413291308b2d92adc3c0ba2978d6787153ab2e4d860be7bb6d925f39544f8cb0',
}
STAGES = {'M0': (9,10,41,46,47,48,49,88,281,282,283,284,290,291),
          'M1': (2,3,4,5,6,13,14,15,16,17,18),
          'M2': (*range(28,41),119,173,174,304)}
REQUIRED = {f'E{i:03d}': stage for stage, ids in STAGES.items() for i in ids}
REQUIRED.update({'LC07':'M0','E299':'M3c'})
E_IDS = tuple(f'E{i:03d}' for i in range(1,332))
PLAY_IDS = tuple(f'PLAY{i:02d}' for i in range(1,14))
DISPOSITIONS = {'PARTIAL_LOCAL','MISSING','BLOCKED_LOCAL','HUMAN_NOT_RUN'}

class AuditError(ValueError): pass

def digest(b): return hashlib.sha256(b).hexdigest()

def read_pinned(root, path, expected):
    root = Path(root).resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root): raise AuditError('path escape')
    try: b = target.read_bytes()
    except OSError as exc: raise AuditError('missing evidence: '+path) from exc
    if digest(b) != expected: raise AuditError('digest mismatch: '+path)
    return b

def unique(rows, key, expected=None):
    out = {row[key]: row for row in rows}
    if len(out) != len(rows) or (expected is not None and set(out) != set(expected)):
        raise AuditError('duplicate or missing ID: '+key)
    return out

def load_registers(root):
    tables = [list(csv.DictReader(io.StringIO(read_pinned(root, 'validation/v0.11/'+name, sha).decode('utf-8-sig')))) for name,sha in SOURCES.items()]
    e,d,f,p = tables
    unique(e,'id',E_IDS); unique(p,'id',PLAY_IDS); unique(f,'id',E_IDS[300:]); unique(d,'draft_id')
    if len(d)!=88 or sum(r['primary_family'] in PLAY_IDS for r in d)!=23: raise AuditError('draft coverage')
    if any(r['primary_family'] not in E_IDS+PLAY_IDS for r in d): raise AuditError('unknown family')
    if any(r['execution_status']!='NOT_RUN' for r in e) or any(r['status']!='NOT_RUN' for r in d+f+p): raise AuditError('unexpected formal result')
    idx = indexed_crosswalk(d)
    for r in f+p:
        if set((r.get('draft_subcases') or r['primary_subcases']).split('/')) != set(idx[r['id']]): raise AuditError('crosswalk mismatch')
    return e,d,f,p

def scan_crosswalk(d):
    return {k: tuple(r['draft_id'] for r in d if r['primary_family']==k) for k in E_IDS+PLAY_IDS}

def indexed_crosswalk(d):
    out = {k: [] for k in E_IDS+PLAY_IDS}
    for r in d: out[r['primary_family']].append(r['draft_id'])
    return {k:tuple(v) for k,v in out.items()}

def strict_json(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise AuditError('duplicate JSON key')
        out[k]=v
    return out

def audit(root):
    root=Path(root)
    e,d,f,p=load_registers(root)
    # The reviewed candidate map is pinned independently of the original spec.
    rows=json.loads(read_pinned(root,'validation/m3c01_candidates.json', CANDIDATE_SHA),object_pairs_hook=strict_json)
    if not set(REQUIRED)<=set(rows) or not set(PLAY_IDS)<=set(rows): raise AuditError('missing prerequisite')
    if set(rows)-set(E_IDS+PLAY_IDS+('LC07',)): raise AuditError('unknown candidate ID')
    checked={}
    for k,r in rows.items():
        if r['disposition'] not in DISPOSITIONS or not r['remaining'].strip(): raise AuditError('invalid disposition')
        if k in REQUIRED and r['stage']!=REQUIRED[k]: raise AuditError('wrong prerequisite stage')
        if k in PLAY_IDS and r['disposition']!='HUMAN_NOT_RUN': raise AuditError('human evidence not available')
        if r['disposition'] in {'PARTIAL_LOCAL','BLOCKED_LOCAL'} and not r['references']: raise AuditError('missing local reference')
        for ref in r['references']:
            path=ref['path']; sha=ref['sha256']
            if path in checked and checked[path]!=sha: raise AuditError('conflicting digest')
            if path not in checked: read_pinned(root,path,sha); checked[path]=sha
    crosswalk=indexed_crosswalk(d)
    result={'admission':'BLOCKED','formal_E':{'NOT_RUN':len(e)},'formal_PLAY':{'NOT_RUN':len(p)},'draft_subcases':{'engineering':65,'PLAY':23},'candidate_rows':len(rows),'verified_reference_files':len(checked),'required_counts':{s:len(ids) for s,ids in STAGES.items()},'required_additional':['LC07','E299'],'open_prerequisites':list(REQUIRED),'known_blockers':['M0/M1/M2 formal gates OPEN','M1 coupled coastal candidate 15.72% exceeds 10%','E299 evaluation and admission not approved','No human PLAY runs'],'families':[{'id':k,'formal':'NOT_RUN','disposition':rows.get(k,{}).get('disposition','UNREVIEWED'),'draft_subcases':crosswalk[k]} for k in E_IDS+PLAY_IDS]}
    return result

CANDIDATE_SHA = '2b56b9af6c87a9c69341baa919f5de4da9a5e8ceb96f9d974ee579ec497ae7ba'
