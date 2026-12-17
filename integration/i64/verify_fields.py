"""Normalize the I63 verifier's histogram field only; reject malformed keys/counts."""
import json,re
FIELDS=('head','tick_ns','receipt_audits','new_receipt_audits','new_dt_counts','new_max_cfl','schedule_trials','export_ng','carbon_export_ng','state_pin','db_sha256','db_bytes')
def histogram(h):
    if type(h) is not dict:raise ValueError('histogram type')
    out={}
    for k,v in h.items():
        if type(k) is int:n=k
        elif type(k) is str and re.fullmatch(r'[1-9][0-9]{0,6}',k):n=int(k)
        else:raise ValueError('histogram key')
        if not 1<=n<=1000000 or type(v) is not int or v<=0 or n in out:raise ValueError('histogram bounds/duplicate')
        out[n]=v
    return out

def compare(v,r):
    for k in FIELDS:
        a,b=v[k],r[k]
        equal=histogram(a)==histogram(b) if k=='new_dt_counts' else json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
        if not equal:raise ValueError('replay differs: '+k)
