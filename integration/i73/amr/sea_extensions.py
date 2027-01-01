# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Recheck the two independent page-delta restores on the original physical cut.

Use only after trusted restoration and replay. No writes, no inferred prefixes.
"""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys

from parallel_replay import ro
from restore_sea import coverage
from run_basin import bound, need
from run_sea_front import seal
from sea_sections import inspect, compare


def read(path, trusted):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest()==trusted, 'untrusted evidence')
    return json.loads(raw)


def check(base, manifest, trust, fine, adaptive):
    doc = read(manifest, trust)
    need(set(coverage(doc))=={'L4','A1'}, 'recovery set')
    runs = {}
    for world in ('L1','L2'):
        rec = doc['worlds'][world]
        d = base/world
        w = rec['world']
        need(rec['proof']['full_chain']=='PASS' and rec['proof']['head']==w['head'],
             'uniform evidence')
        inventory = read(d/'proof/inventory.json', rec['inventory_sha256'])
        runs[world] = inspect(base/'root', d/'world', rec['writer']['sha256'], inventory)
    for world, (d, delta, pin) in (('L4',fine),('A1',adaptive)):
        ext = read(delta,pin)
        source = doc['worlds'][world]
        front = world=='A1'
        need(ext['trusted_manifest']==trust and ext['basis']==source['database'] and
             ext['basis_head']==source['world']['head'], 'wrong recovery point')
        writer = ext['writer_sha256']
        path,w = (seal if front else bound)(d,writer)
        need(w['head']==ext['head'] and w['db_sha256']==ext['target']['sha256'] and
             w['db_bytes']==ext['target']['size_bytes'] and w['factor']==source['world']['factor'],
             'wrong extension')
        seq,epoch,tick,h = ext['basis_head']
        with closing(ro(path)) as db:
            raw, = db.execute('select body from epoch_events where seq=?',(seq,)).fetchone()
            event = json.loads(raw)
            need(sha256(raw.encode()).hexdigest()==h and
                 [event[k] for k in ('seq','epoch','tick')]==[seq,epoch,tick], 'ancestor')
        hashes = {f['name']:f['sha256'] for f in ext['files']}
        proof = read(d/(world+'-proof.json'),hashes[world+'-proof.json'])
        inventory = read(d/(world+'-inventory.json'),hashes[world+'-inventory.json'])
        need(proof['head']==w['head'] and proof['rows']==w['head'][0]+1 and proof['one_second']
             and proof['full_chain']==proof['integrity']=='PASS','extension evidence')
        runs[world] = inspect(base/'root',d,writer,inventory,front=front)
        need(runs[world][0]['cut_closure']=='PASS','open extension account')
    return compare(runs)


if __name__=='__main__':
    _,base,manifest,pin,f,mf,pf,a,ma,pa=sys.argv
    result = check(Path(base).resolve(),Path(manifest),pin,
                   (Path(f).resolve(),Path(mf),pf),(Path(a).resolve(),Path(ma),pa))
    print(json.dumps(result,indent=2,sort_keys=True))
