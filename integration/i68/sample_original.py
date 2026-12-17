"""Read-only unmodified physical model and receipt audits of boundary events.
Sampling is not full replay and never admits M1.
"""
import json, sqlite3, time
from pathlib import Path
from types import SimpleNamespace
from fractions import Fraction as F
from run_uniform import model_for
from run_common import sha,load_audit
from adaptive_coast import choose
from checkpoint import inspect
w=Path(__file__).resolve().parents[1];r=w/'I62';d=w/'I68';b=w/'I33'/'positive'
for f,p,n0 in [(1,w/'I67'/'parent.sqlite',576),(2,w/'I65'/'f2.sqlite',112),(4,w/'I65'/'f4.sqlite',112)]:
 a=SimpleNamespace(overlay=r/'overlay',base=b,base_archive=w.parent/'files'/'I33.zip',carbon=r/'carbon',i59=r/'i59',i61=r/'i61',source=r/f'inputs/f{f}.sqlite',factor=f)
 m=model_for(a)
 from src.r02_epoch_ledger import canonical,pin
 audit,_=load_audit(r/'overlay'/'test_bounded.py');path=d/f'f{f}.sqlite';before=sha(path);s=inspect(p,path,f);seqs=[n0+1,s['head'][0]];rows=[]
 with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  for n in seqs:
   old,expected=[json.loads(db.execute('SELECT body FROM epoch_events WHERE seq=?',(i,)).fetchone()[0]) for i in (n-1,n)]
   dt,trials=choose(m,old['state'],10**9);assert dt==expected['request']['dt_ns'] and trials[-1][1]==expected['receipt']['cfl']
   state,receipt=m(old['state'],'advance',expected['request']);assert canonical(state)==canonical(expected['state']) and canonical(receipt)==canonical(expected['receipt'])
   gross,err,cancel=audit(m,old['state'],state,receipt)
   rows.append(dict(seq=n,tick_ns=expected['tick'],state_pin=pin(state),receipt_pin=pin(receipt),original_model_exact=True,receipt_audit='PASS'))
 assert sha(path)==before
 print(json.dumps(dict(factor=f,db_sha256=before,samples=rows,scope='two boundary events; not full replay'),sort_keys=True),flush=True)
