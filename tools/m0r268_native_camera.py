import sys,tempfile,json
from pathlib import Path
from src.m0 import digest
from tools.experiment_m0r265_e016 import exercise
from tools.experiment_m0r79_global_local import SOURCE
from src.globe_local_candidate import SOURCE_SHA
import hashlib
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SOURCE_SHA
mode=sys.argv[1]
ref=json.loads(Path('evidence/m0r265_raw/science1.json').read_text())
with tempfile.TemporaryDirectory() as d:
 result,_=exercise(d,'none' if mode=='negative' else mode,mode=='negative')
if mode=='negative':
 assert result['authority']['final']!=ref['reference']['final'];out={'mode':mode,'different':True,'authority_hash':digest(result['authority'])}
else:
 assert result['authority']==ref['reference'];m=dict(views=len(result['views']),publications=result['publications'],rejections=result['rejections'],residuals=result['residuals'],authority_hash=digest(result['authority']));assert m==ref['modes'][mode]
 if mode in ('moving','demand'):assert digest(result['views'])==ref['moving_view_hash']
 out=dict(mode=mode,**m,view_hash=digest(result['views']),source_sha=SOURCE_SHA,exact_reference_match=True)
print(json.dumps(out,sort_keys=True))
