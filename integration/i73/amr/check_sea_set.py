# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Run a serial, all-snapshots verification in an already authenticated runtime."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from restore_amr import check,sha,require
from restore_sea import CODES,coverage

A = Path(__file__).resolve().parent
I = A.parent


def check_set(base,manifest,trust,dest,*,only=None):
    raw = manifest.read_bytes()
    require(sha256(raw).hexdigest()==trust,'external pin')
    doc = json.loads(raw)
    partial = coverage(doc)
    require(only is None or only in CODES,'unknown world')
    codes = CODES if only is None else (only,)
    require(I==base/'engine/integration/i73','use restored code')
    root = base/'root'
    paths = [A,I,I.parent/'i72',root/'I62/code',root/'I65',root/'I67',root/'I69',
             root/'I33/positive/tools']
    env = dict(os.environ,M1_ROOT=str(root),PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',
               PYTHONPATH=os.pathsep.join(map(str,paths)))
    require(not os.path.lexists(dest),'new verification output')
    dest.mkdir()

    def invoke(label,script,*args):
        p = dest/(label+'.json')
        with p.open('xb') as out,(dest/(label+'.log')).open('xb') as err:
            subprocess.run([sys.executable,str(script),*map(str,args)],env=env,check=True,
                           stdout=out,stderr=err)
        return json.loads(p.read_bytes())

    for k in codes:
        rec = doc['worlds'][k]
        world = base/k/'world'
        front = k=='A1'
        physical_id = 'controller' if front else 'model'
        for name in ('writer','database'):
            check(world/rec[name]['name'],rec[name])
        print('Replaying from genesis',k,flush=True)
        pin = rec['writer']['sha256']
        replay = invoke(k+'_replay',A/'run_sea_front.py' if front else I/'run_basin.py',
                        world,'--replay',pin)
        w = rec['world']
        require(replay[physical_id]==w[physical_id] and replay['head']==w['head'] and
                replay['factor']==w['factor'] and replay['one_second'] is (k not in partial) and
                replay['full_chain']==replay['integrity']=='PASS','full replay')
        report = invoke(k+'_inventory',A/'sea_accounts.py' if front else I/'basin_accounts.py',
                        world,pin)
        evidence = base/k/'proof/inventory.json'
        require(sha(evidence)==rec['inventory_sha256'] and report==json.loads(evidence.read_bytes())
                and not any(report['exact_residuals'].values()),'inventory differs')
        print('PASS',k,'through',w['head'][2],'ns',flush=True)
    if only is not None:
        print('Single saved chain only. No set verdict. M1 NOT_ADMITTED.')
        return
    result = invoke('sections',A/'sea_sections.py',base,manifest,trust)
    require(result==doc['sections'],'section diagnostics differ')
    if partial:
        print('PASS four full seconds and two shorter saved chains. M1 NOT_ADMITTED.')
        return
    print('PASS six full same-model replays and section checks. M1 NOT_ADMITTED.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('manifest',type=Path)
    p.add_argument('trusted')
    p.add_argument('output',type=Path)
    p.add_argument('--only',choices=CODES,help='replay one entire stored chain in a fresh process')
    a = p.parse_args()
    check_set(a.base.resolve(),a.manifest.resolve(),a.trusted,a.output,only=a.only)
