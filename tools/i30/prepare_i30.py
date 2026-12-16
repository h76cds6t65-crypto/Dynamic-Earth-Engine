"""Generate isolated I30 from immutable I29 native coast checkout."""
from pathlib import Path
import hashlib,shutil,sys

def blob(p):
    raw=p.read_bytes();return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def patch(p,old,new):
    s=p.read_text();assert s.count(old)==1,(p,old);p.write_text(s.replace(old,new))
def prepare(base,dst,helper):
    assert not dst.exists()
    shutil.copytree(base,dst,ignore=shutil.ignore_patterns('__pycache__'))
    c=dst/'src/m1_authority_coast.py';d=dst/'src/m1_coast_durable.py';h=dst/'src/m1_capped_donor.py'
    assert blob(c)=='ee6a0a3c5f79ba17bd7f81f1bcab36bb31618681'
    assert blob(d)=='0752c138952af701effdbe640af23c6d90c83edc'
    shutil.copyfile(helper,h)
    patch(c,'from src.m1_donor_projection_candidate import project_donor','from src.m1_capped_donor import capped_donor')
    patch(c,'groups={}; projected={}; changes=[]','groups={}; projected={}; changes=[]; cap_count=0; max_delta=0.; group_audit=[]')
    patch(c,"groups.setdefault(group,[]).append((ident,v['paid']*KG))","groups.setdefault(group,[]).append((ident,v['v'],v['paid']))")
    patch(c,"""        opening=sum(m for _,m in cells[i]['active']) if bed else cells[i]['susp_ng']
        try: paid=dict(project_donor(opening,rows))
        except ValueError as e: raise Rejected(f'I29 donor {i} {bed} tick {s["tick"]}: {e}') from e
        for ident,value in rows:
""","""        packets=[m for _,m in cells[i]['active']] if bed else [cells[i]['susp_ng']]
        try: result,delta,capped=capped_donor(packets,rows);paid=dict(result)
        except ValueError as e: raise Rejected(f'I30 donor {i} {bed} tick {s["tick"]}: {e}') from e
        cap_count+=capped;max_delta=max(max_delta,float(delta));group_audit.append([i,bed,packets,rows,result,str(delta),capped])
        for ident,_,worker_paid in rows:
            value=worker_paid*KG
""")
    patch(c,'donor_rounding=changes)','donor_rounding=changes,donor_cap=dict(groups=len(groups),capped=cap_count,max_worker_delta_ng=max_delta,audit_hash=digest(group_audit)))')
    patch(d,"'ee6a0a3c5f79ba17bd7f81f1bcab36bb31618681'",repr(blob(c)))
    patch(d,'def check_sources():',f"PINS[str(Path(c.__file__).with_name('m1_capped_donor.py'))]={blob(h)!r}\n\ndef check_sources():")
    patch(d,"branch=f'm1-coast-durable-i29-strict-f{factor}'","branch=f'm1-coast-durable-i30-exactcap-f{factor}'")
    print({'coast':blob(c),'durable':blob(d),'helper':blob(h)})
if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))
