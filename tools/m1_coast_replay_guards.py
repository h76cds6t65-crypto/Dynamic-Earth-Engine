"""Separate bounded negative controls on the read-only replay proof."""
from pathlib import Path
import json,copy,tempfile,sys
import m1_coast_replay_segments as m
from src.m0 import digest
p=Path(sys.argv[1]);root=Path(sys.argv[2]);q=root/'run/f4.sqlite';good=json.loads((root/'f4_replay_certificate.json').read_text())
cases=[('digest',lambda x:x.update(digest='0'*64),False,q),('state',lambda x:next(c for c in x['state']['coast']['cells'] if c['id'] not in x['state']['coast']['sea'] and c['water_ng']>0).update(q=[1.,0.]),True,q),('chain',lambda x:x.update(chain='0'*64),True,q),('scope',lambda x:x.update(target='0'*64),True,q),('history',lambda x:x['history'].pop(),True,q),('wrong target',lambda x:None,False,root/'run/f2.sqlite')]
for i in map(int,sys.argv[3:]):
    name,mutate,rehash,target=cases[i]
    with tempfile.TemporaryDirectory() as t:
        x=copy.deepcopy(good);mutate(x)
        if rehash:x.pop('digest');x['digest']=digest(x)
        f=Path(t)/'test.json';f.write_text(json.dumps(x))
        try:m.run(p,target,f,0)
        except (ValueError,m.d.Rejected) as e:
            expected=['certificate digest','certificate state/chain','certificate state/chain','certificate scope','certificate history','archive/database pin'][i]
            if str(e)!=expected:raise
            out={'name':name,'error':str(e),'type':type(e).__name__};(root/f'guard{i}.json').write_text(json.dumps(out,sort_keys=True)+'\n');print(json.dumps(out),flush=True)
        else:raise RuntimeError('accepted corruption '+name)
