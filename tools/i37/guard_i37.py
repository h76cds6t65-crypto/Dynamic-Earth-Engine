"""Negative controls on local replay continuation certificate."""
import copy,json,tempfile,sys
from pathlib import Path
from replay_i37 import run,sha
from src.m0 import digest
root=Path(sys.argv[1]);cert=Path(sys.argv[2]);good=json.loads(cert.read_text());results=[]
for name,mutate,rehash,expected in [
 ('digest',lambda q:q.update(certificate_digest='0'*64),False,'certificate digest'),
 ('source',lambda q:q.update(source_manifest_sha256='0'*64),True,'certificate scope'),
 ('chain',lambda q:q.update(chain='0'*64),True,'certificate history/state'),
 ('history',lambda q:q['history'][0].update(receipt_sha256='0'*64),True,'certificate history/state'),
 ('missing_prefix',lambda q:q['history'].pop(),True,'prefix length'),
]:
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);q=copy.deepcopy(good);mutate(q)
        if rehash:q.pop('certificate_digest');q['certificate_digest']=digest(q)
        (p/'f1_replay.json').write_text(json.dumps(q))
        try:run(root,p,1,0)
        except ValueError as e:
            if str(e)!=expected:raise
            results.append(dict(case=name,status='PASS_REJECTED',reason=str(e)))
        else:raise RuntimeError('accepted '+name)
print(json.dumps(results,sort_keys=True,indent=2))
