"""Compose the original-model I69 range audits with the exact qualified I68 parents."""
import json,sys
from fractions import Fraction as F
from pathlib import Path
from checkpoint import inspect,sha,need
from resume_qualified import PINS,parent_pin
from parallel_replay import worker
PARENT_TOTALS={2:(853325927047455,31743293022994),4:(371467767758350,13501399051501)}
def verify(root,f):
    d=root/'I70';p=root/'I68'/f'f{f}.sqlite';out=d/f'f{f}.sqlite';s=inspect(p,out,f);parent_pin(p,f)
    files=sorted(d.glob(f'f{f}_audit_*.json'),key=lambda p:int(p.stem.split('_')[-1]));ranges=[json.loads(p.read_text()) for p in files];n=PINS[f][2];prev=PINS[f][3];export,carbon=PARENT_TOTALS[f];count=0
    for part in ranges:
        need(part['lo']==n+1 and part['opening']==prev and part['audits']==part['hi']-part['lo']+1 and part['tick']==part['hi']*1000000,'suffix coverage/boundary')
        export+=F(part['export_ng']);carbon+=part['carbon_export_ng'];need(export==F(part['final_export']) and carbon==part['final_carbon'],'suffix cumulative export');n=part['hi'];prev=part['closing'];count+=part['audits']
    need(n==s['head'][0] and prev==s['head'][3] and count==s['new_events'] and export==F(s['export_ng']) and carbon==s['carbon_export_ng'],'suffix final')
    return dict(structural=s,suffix_receipt_audits=count,suffix_inventory_residual_exact=0,range_evidence={p.name:sha(p) for p in files},original_full_new_db_replay='NOT_RUN',scope='qualified I68 exact prefix plus original I69 new-event workers; no Dots new DB replay')
if __name__=='__main__':
    r=Path(sys.argv[1]).resolve();f=int(sys.argv[2]);print(json.dumps(verify(r,f),sort_keys=True,indent=2))
