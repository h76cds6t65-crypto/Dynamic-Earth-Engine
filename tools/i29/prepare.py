"""Create a distinct candidate checkout from pinned I28 native coast sources."""
from pathlib import Path
import hashlib, shutil, sys

def blob(p):
    raw=p.read_bytes();return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def patch(path, old, new):
    s=path.read_text();assert s.count(old)==1,(path,old);path.write_text(s.replace(old,new))
def prepare(base,dst,helper):
    assert not dst.exists()
    shutil.copytree(base,dst,ignore=shutil.ignore_patterns('__pycache__'))
    c=dst/'src/m1_authority_coast.py'; d=dst/'src/m1_coast_durable.py'; h=dst/'src/m1_donor_projection_candidate.py'
    assert blob(c)=='4b61a97def21534fa9ad17e77f8f6ad6b3a4b6ec'
    assert blob(d)=='59a7565310025871ba25845117e8cf1558ad86ca'
    assert blob(helper)=='5db67abcd4e203ebca2177358e0fa30a893a2833'
    shutil.copyfile(helper,h)
    patch(c,'from src.m0 import canonical, digest, Rejected','from src.m0 import canonical, digest, Rejected\nfrom src.m1_donor_projection_candidate import project_donor')
    patch(c,"    for v in r['rows']:\n", """    groups={}; projected={}; changes=[]
    for v in r['rows']:
        i,j,k,axis=v['i'],v['j'],v['kind'],v['axis']; key=(i,j,k,axis)
        need(v['k']==0 and key in expected,'solid membership')
        need(b.finite(v['paid']) and b.finite(v['v']) and 0<=v['paid']<=v['v']+1e-13,'solid payment')
        group=(i,k in 'EB'); ident=f'{j}:{k}:{axis}'
        groups.setdefault(group,[]).append((ident,v['paid']*KG))
    for (i,bed),rows in groups.items():
        opening=sum(m for _,m in cells[i]['active']) if bed else cells[i]['susp_ng']
        try: paid=dict(project_donor(opening,rows))
        except ValueError as e: raise Rejected(f'I29 donor {i} {bed} tick {s["tick"]}: {e}') from e
        for ident,value in rows:
            j,k,axis=ident.split(':'); key=(i,int(j),k,int(axis)); q=paid[ident]
            projected[key]=q
            if q!=round(value): changes.append([*key,value,round(value),q])
    for v in r['rows']:
""")
    patch(c,"q=round(v['paid']*KG)\n        if k in 'EB'", "q=projected[key]\n        if k in 'EB'")
    patch(c,"raw_hash=digest({k:v for k,v in r.items() if k!='calls'}))", "raw_hash=digest({k:v for k,v in r.items() if k!='calls'}),donor_rounding=changes)")
    patch(d,"'4b61a97def21534fa9ad17e77f8f6ad6b3a4b6ec'",repr(blob(c)))
    patch(d,"def check_sources():",f"PINS[str(Path(c.__file__).with_name('m1_donor_projection_candidate.py'))]={blob(h)!r}\n\ndef check_sources():")
    patch(d,"branch=f'm1-coast-durable-v1-f{factor}'", "branch=f'm1-coast-durable-i29-strict-f{factor}'")
    print({'coast':blob(c),'durable':blob(d),'helper':blob(h)})
if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))
