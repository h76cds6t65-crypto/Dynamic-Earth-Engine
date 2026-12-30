"""Run the seven receipt tests against every assembled map."""
import json, os, subprocess, sys
from pathlib import Path

folder=Path(sys.argv[1])
routes=json.loads((folder/'regions.json').read_bytes())
if len(routes)!=8: raise RuntimeError('Incomplete atlas')
for name,url in routes.items():
    path=folder/url.split('?')[0]
    subprocess.run(['node','--test',str(Path(__file__).with_name('test_live_storage.mjs'))],
                   check=True,env=dict(os.environ,PAGE=str(path)))
    print('PASS',name,flush=True)
