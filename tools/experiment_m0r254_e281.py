import json,io
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from src import historical_precedence as h,e281_precedence_receipt as c
from src.m0 import Rejected
GUIDE=Path(__file__).resolve().parents[1]/'guidance/Dynamic_Earth_Engine_v0.11.zip'
def independent(z,v,p):
    if v==h.CURRENT:return z.read(h.ROOT+p)
    name=h.BASELINES[v][0]; prefix='Dynamic_Earth_Engine_'+v+'/' if v.startswith('v') else ''
    with ZipFile(io.BytesIO(z.read(h.ROOT+'historical_baselines/'+name))) as n:return n.read(prefix+p)
def check_edits(r):
    a=r.old.raw.splitlines(keepends=True);b=r.current.raw.splitlines(keepends=True);x=[];y=[];i=j=0
    for tag,i1,i2,j1,j2 in r.edits:
        assert (i,j)==(i1,j1) and i2>=i1 and j2>=j1
        if tag=='equal':assert a[i1:i2]==b[j1:j2]
        elif tag=='insert':assert i1==i2 and j2>j1
        elif tag=='delete':assert j1==j2 and i2>i1
        elif tag=='replace':assert i2>i1 and j2>j1
        else:raise AssertionError(tag)
        x.extend(a[i1:i2] if tag=='equal' else b[j1:j2]); y.extend(b[j1:j2] if tag=='equal' else a[i1:i2]);i,j=i2,j2
    assert (i,j)==(len(a),len(b)) and b''.join(x)==r.current.raw and b''.join(y)==r.old.raw

def run():
    s=h.load(GUIDE);t=c.compiled(s);rows=[];checks=rejects=0
    with ZipFile(GUIDE) as z:
        for k in c.KEYS:
            r=c.resolve(s,*k);assert c.lookup(t,*k)==r;check_edits(r)
            for source in (r.old,r.current,r.authority,*r.supporting):
                raw=independent(z,source.version,source.path);assert raw==source.raw and sha256(raw).hexdigest()==source.sha256;checks+=1
            if k in c.F01_KEYS:
                assert c.NEW_ANCHOR in r.current.raw.decode() and c.OLD_ANCHORS[k[1]] in r.old.raw.decode() and r.old.raw!=r.current.raw
            f,v,o,n,topic=k
            bad=[(f,v,o,n,topic+'!'),(f,h.CURRENT,o,n,topic),(f,v,'../'+o,n,topic),(f,v,o,n+'!',topic),('UNKNOWN',v,o,n,topic), (f,[],o,n,topic)]
            for item in bad:
                for call in (lambda:c.resolve(s,*item),lambda:c.lookup(t,*item)):
                    try:call();raise AssertionError('accepted unknown key')
                    except Rejected:rejects+=1
            rows.append(dict(key=k,old_sha=r.old.sha256,current_sha=r.current.sha256,authority_sha=r.authority.sha256,supporting=[p.sha256 for p in r.supporting],edit_ops=len(r.edits),changed_ops=sum(x[0]!='equal' for x in r.edits),disposition=r.disposition))
    return dict(rules=len(rows),new_f01=len(c.F01_KEYS),old_rules=len(h.RULES),source_checks=checks,exact_bidirectional_diffs=len(rows),rejections=rejects,rows=rows,scope='local evidence, no semantic inference or formal promotion')
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
