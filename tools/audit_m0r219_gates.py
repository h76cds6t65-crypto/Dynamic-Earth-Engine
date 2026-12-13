"""Bounded evidence index; never an admission authority."""
import argparse,json,statistics,time
from pathlib import Path
from src import admission_audit as a

INDEX='validation/m0r219_evidence_index.json'
INDEX_SHA='7d6540f8f8002c0d1310576914edec0a3671a80dc8dcd9673ef2a636e4dec544'
GUIDE='guidance/Dynamic_Earth_Engine_v0.11.zip'
GUIDE_SHA='2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99'
IDS=tuple(k for k,v in a.REQUIRED.items() if v in ('M0','M1'))

def load_index(root):
    return json.loads(a.read_pinned(root,INDEX,INDEX_SHA),object_pairs_hook=a.strict_json)

def reference_check(root, rows, indexed=True):
    checked={}; reads=0
    for r in rows:
        for ref in r['references']:
            p,sha=ref['path'],ref['sha256']
            if p in checked and checked[p]!=sha: raise a.AuditError('conflicting reference digest')
            if not indexed or p not in checked:
                a.read_pinned(root,p,sha); reads+=1
            checked[p]=sha
    return checked,reads

def audit(root, rows=None):
    root=Path(root); a.read_pinned(root,GUIDE,GUIDE_SHA)
    original=a.audit(root)
    rows=load_index(root) if rows is None else rows
    idx=a.unique(rows,'id',IDS)
    for r in rows:
        if set(r)!={'id','category','scope','references'} or not r['category'].strip() or not r['scope'].strip() or not r['references']:
            raise a.AuditError('invalid evidence row')
        if any(set(ref)!={'path','sha256'} or not ref['path'].startswith('docs/') or not ref['path'].endswith('_review.md') for ref in r['references']):
            raise a.AuditError('invalid evidence reference')
    indexed,n=reference_check(root,rows); scanned,m=reference_check(root,rows,False)
    if indexed!=scanned: raise a.AuditError('reference comparison mismatch')
    old=json.loads(a.read_pinned(root,'validation/m3c01_candidates.json',a.CANDIDATE_SHA),object_pairs_hook=a.strict_json)
    e,*_=a.load_registers(root); register={r['id']:r for r in e}
    result=[]
    for id in IDS:
        r=idx[id]; orig=register.get(id,{})
        result.append({'id':id,'stage':a.REQUIRED[id],'formal':'NOT_RUN','historical_disposition':old[id]['disposition'],'test':orig.get('test','clean environment LC07'),'original_pass_condition':orig.get('original_pass_condition','original LC07 in v0.11 75/78; independent clean environment'),'historical_remaining':old[id]['remaining'],'category':r['category'],'scope':r['scope'],'references':r['references']})
    return {'admission':original['admission'],'formal_E':original['formal_E'],'formal_PLAY':original['formal_PLAY'],'open_prerequisites':original['open_prerequisites'],'required_counts':original['required_counts'],'focused_rows':len(result),'unique_supplemental_refs':len(indexed),'indexed_reads':n,'scan_reads':m,'families':result,'next':'M220: preregister independent smooth pre-shock flat-bed simple-wave characteristic reference if compatible; no repeat of M184/M200/M211; separate fixed-dx dt and fixed-dt dx; otherwise rotate.'}

def cost(root):
    rows=load_index(root); pairs=[]
    for i in range(5):
        pair={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns(); value,n=reference_check(root,rows,mode); elapsed=time.perf_counter_ns()-t
            pair[str(mode)]={'ns':elapsed,'reads':n,'value':value}
        if pair['True']['value']!=pair['False']['value']: raise a.AuditError('unequal output')
        for v in pair.values(): del v['value']
        pairs.append(pair)
    ratios=[p['True']['ns']/p['False']['ns'] for p in pairs]; wins=sum(r<1 for r in ratios)
    return {'scope':'supplemental review hash reads only, warm local process, not engine','pairs':pairs,'median_ratio':statistics.median(ratios),'wins':wins,'pass_screen':statistics.median(ratios)<=.90 and wins>=4}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--cost',action='store_true'); args=p.parse_args()
    print(json.dumps(cost(args.root) if args.cost else audit(args.root),ensure_ascii=False,indent=2,sort_keys=True))
