"""Full original Ledger replay and I58 receipt audit on an I63 restored copy."""
import argparse,json
from pathlib import Path
from run_common import preflight,source,mask,load_audit,sha,need
from adaptive_coast import verify

def run(a):
    preflight(a)
    from bounded import BoundedSurface
    r=json.loads(a.result.read_text());need(sha(a.output)==r['db_sha256'],'restored bytes')
    m=BoundedSurface(source(a.source,r['factor']),mask(r['factor']));audit,_=load_audit(a.overlay/'test_bounded.py')
    v=verify(a.output,m,tuple(r['head']),audit,tuple(r['parent_head']),r['target_ns'],r['max_dt_ns'])
    for k in ('head','tick_ns','receipt_audits','new_receipt_audits','new_dt_counts','new_max_cfl','schedule_trials','export_ng','carbon_export_ng','state_pin','db_sha256','db_bytes'):
        need(json.dumps(v[k],sort_keys=True)==json.dumps(r[k],sort_keys=True),'replay differs: '+k)
    print(json.dumps(v,indent=2,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('overlay','base','base_archive','carbon','i59','i61','source','output','result'):p.add_argument(name,type=Path)
    run(p.parse_args())
