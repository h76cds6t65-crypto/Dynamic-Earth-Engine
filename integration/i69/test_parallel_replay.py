"""Fail-closed controls using the pinned I65 coarse history and real original model."""
import copy,json,hashlib,shutil,sqlite3,tempfile
from pathlib import Path
from parallel_replay import aggregate,run,worker,sha
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'I65/f1.sqlite';EXPECT=json.loads((ROOT/'I65/f1.json').read_text());checks=[]
def reject(label,fn):
    try:fn()
    except (ValueError,AssertionError):checks.append(label)
    else:raise AssertionError('accepted: '+label)
# Tiny synthetic receipts test only the cross-worker completeness reducer.
p={'lo':1,'hi':1,'audits':1,'opening':'g','closing':'a','tick':1000000,'dt_counts':{'1000000':1},'max_cfl':.1,'export_ng':'3','carbon_export_ng':1,'gross':dict.fromkeys('EDBT','0'),'windows':{},'final_export':'3','final_carbon':1}
q={**p,'lo':2,'hi':2,'opening':'a','closing':'b','tick':2000000,'final_export':'6','final_carbon':2}
head=[2,0,2000000,'b'];assert aggregate([p,q],head)['receipt_audits']==2
for label,parts in [('gap',[q]),('overlap',[p,p]),('bad boundary',[p,{**q,'opening':'x'}]),('wrong count',[p,{**q,'audits':0}]),('wrong cumulative export',[p,{**q,'final_export':'7'}]),('wrong carbon',[p,{**q,'final_carbon':3}]),('truncated',[p])]:reject(label,lambda parts=parts:aggregate(parts,head))
reject('wrong head',lambda:aggregate([p,q],[2,0,2000000,'x']))
reject('wrong external DB digest',lambda:run(ROOT,1,DB,{**EXPECT,'db_sha256':'0'*64},1))
# A forged but internally rehashed first event is still rejected by original physics.
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'copy.sqlite';shutil.copyfile(DB,path)
    with sqlite3.connect(path) as c:
        raw=c.execute('SELECT body FROM epoch_events WHERE seq=1').fetchone()[0];b=json.loads(raw);b['state']['carbon_out']+=1
        raw=json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False);h=hashlib.sha256(raw.encode()).hexdigest();c.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=1',(h,raw))
    digest=sha(path);reject('rehashed false physical event',lambda:worker(ROOT,1,path,1,1,digest));assert sha(path)==digest
assert sha(DB)==EXPECT['db_sha256']
print(json.dumps({'controls':checks,'passed':len(checks),'source_unchanged':True},sort_keys=True))
