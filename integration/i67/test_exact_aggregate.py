"""Paired exact historical event checks; no new trajectory, all parents readonly."""
import json, sqlite3, time, statistics, random, hashlib
from pathlib import Path
from types import SimpleNamespace
from fractions import Fraction as F
from run_uniform import model_for
from run_common import sha,load_audit
from adaptive_coast import choose
from exact_aggregate import exact_aggregate,grouped_mass,geometry_for
w=Path(__file__).resolve().parents[1];r=w/'I62';b=w/'I33'/'positive';d=w/'I67'
results=[]; rng=random.Random(67)
for f,path,seqs in [(1,d/'parent.sqlite',[1,112,576]),(2,w/'I65'/'f2.sqlite',[112]),(4,w/'I65'/'f4.sqlite',[112])]:
 a=SimpleNamespace(overlay=r/'overlay',base=b,base_archive=w.parent/'files'/'I33.zip',carbon=r/'carbon',i59=r/'i59',i61=r/'i61',source=r/f'inputs/f{f}.sqlite',factor=f)
 m=model_for(a)
 from src.r02_epoch_ledger import pin,canonical
 import layered
 if f==1:
  assert grouped_mass(iter([(0,F(1,3)),(1,F(2,3))]))==1
  assert grouped_mass([(0,1),(1,F(1,3))])==F(4,3)
  original=layered.mass
  try:
   with exact_aggregate(m): raise RuntimeError("negative control")
  except RuntimeError: pass
  assert layered.mass is original
  for _ in range(1000):
   layers=tuple((rng.randrange(3),F(rng.randrange(100000),rng.randrange(1,500))) for _ in range(rng.randrange(100)))
   cut=rng.randrange(len(layers)+1); ar=F(rng.randrange(1,100),rng.randrange(1,100));datum=F(rng.randrange(-100,100),3)
   assert grouped_mass(layers)==layered.mass(layers)
   assert geometry_for(layered.PHI,layered.geometry)(layers[:cut],layers[cut:],datum,ar)==layered.geometry(layers[:cut],layers[cut:],datum,ar)
 before=sha(path)
 with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  for seq in seqs:
   old,expected=[json.loads(db.execute('SELECT body FROM epoch_events WHERE seq=?',(i,)).fetchone()[0]) for i in (seq-1,seq)]
   samples=[]
   for j in range(5 if seq==576 else 1):
    pair={}
    from contextlib import nullcontext
    for opt in ([False,True] if j%2==0 else [True,False]):
     start=time.perf_counter()
     with (exact_aggregate(m) if opt else nullcontext()):
      dt,_=choose(m,old['state'],10**9);state,receipt=m(old['state'],'advance',dict(opening=pin(old['state']),dt_ns=dt))
     pair['optimized' if opt else 'reference']=time.perf_counter()-start
     assert dt==expected['request']['dt_ns'] and canonical(state)==canonical(expected['state']) and canonical(receipt)==canonical(expected['receipt'])
    samples.append(pair)
   ratios=[p['optimized']/p['reference'] for p in samples]
   results.append(dict(factor=f,seq=seq,tick_ns=expected['tick'],pairs=samples,median_ratio=statistics.median(ratios),wins=sum(x<1 for x in ratios),state_pin=pin(expected['state']),receipt_pin=pin(expected['receipt'])))
   print(json.dumps(results[-1]),flush=True)
 assert sha(path)==before
print(json.dumps(dict(synthetic=1000,events=results,scope='paired choose+model on stored exact historical event; no new history or full replay'),indent=2))
