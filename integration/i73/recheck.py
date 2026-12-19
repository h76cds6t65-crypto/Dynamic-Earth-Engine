"""Recheck a sealed I73 result without recomputing the physical trajectory.

TRUST must come from an independent record of the completed verification.
Using an untrusted download's own digest authenticates nothing. This tool
does not authorize new physics, candidate changes, or initial admission.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
from time import monotonic

from parallel_replay import ro
from restart import bind
from resume import environment, need, sha
from screen import evaluate, measure
from seal import seal

FACTORS = (1,2,4)
FMT = 'i73-completed-evidence-v1'


def document(path,expected):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==expected,'untrusted evidence')
    return json.loads(raw)


def verify_parts(db,parts,f,replay):
    result = bind(db,parts,f,replay['head'])
    need(len(parts)==replay['ranges'] and all(result[k]==replay[k] for k in result),
         'replay data differ')
    return result['receipt_audits']


def evaluate_proof(root, world, proof, expected):
    environment()
    start = monotonic()
    # A single externally retained digest binds every report, incl. all
    # replay ranges. Source world and writer hashes are bound by each seal.
    index = document(proof/'index.json',expected)
    need(index['format']==FMT and set(index['factors'])=={'1','2','4'},'proof format')
    receipts = {}
    ranges = proof/'ranges'
    for f in FACTORS:
        pins = index['factors'][str(f)]
        saved = document(proof/f'seal{f}.json',pins['seal'])
        files = sorted(ranges.glob(f'f{f}_*.json'))
        need([p.name for p in files]==sorted(pins['ranges']),'missing or extra evidence')
        parts = [document(p,pins['ranges'][p.name]) for p in files]
        # Re-check the sealed writer, environment, genesis, terminal state,
        # both replays and exact reset budgets against actual database bytes.
        rebuilt = json.loads(json.dumps(seal(root,world,ranges,proof,f)))
        for k in ('run_id','recorded_utc'):
            del saved[k],rebuilt[k]
        need(saved==rebuilt,'seal mismatch')
        checked = saved['proof_sha256']
        replay = document(ranges/f'result{f}.json',checked['parallel'])
        need(measure(root,world,f)==document(proof/f'budget{f}.json',checked['budget']),
             'budget mismatch')
        dbpath = world/f'f{f}.sqlite'
        with closing(ro(dbpath)) as db:
            receipts[str(f)] = verify_parts(db,parts,f,replay)
        need(sha(dbpath)==saved['db_sha256'],'world changed')
    gate = evaluate(root,proof,ranges)
    need(gate==document(proof/'gate.json',index['gate']),'numerical check differs')
    need(sha(proof/'index.json')==expected,'evidence changed')
    return dict(receipts_bound=receipts,gate=gate,elapsed_s=monotonic()-start,
                status='RECHECKED',new_physics_replay=False,formal='NOT_ADMITTED')


def record(proof):
    """Index only after completing original serial, parallel, and inventory checks.

    The operator must examine the evidence and retain the digest externally.
    Indexing does not establish trust.
    """
    index = dict(format=FMT,gate=sha(proof/'gate.json'),factors={})
    for f in FACTORS:
        ranges = {p.name:sha(p) for p in sorted((proof/'ranges').glob(f'f{f}_*.json'))}
        need(ranges,'no range proofs')
        index['factors'][str(f)] = dict(seal=sha(proof/f'seal{f}.json'),ranges=ranges)
    with (proof/'index.json').open('x') as dst:
        json.dump(index,dst,sort_keys=True,indent=2)
        dst.flush()
        os.fsync(dst.fileno())
    return sha(proof/'index.json')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('proof',type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--record',action='store_true')
    mode.add_argument('--trusted')
    p.add_argument('--world',type=Path)
    a = p.parse_args()
    if a.record:
        print(record(a.proof))
    else:
        need(a.world is not None,'world required')
        r = evaluate_proof(Path(os.environ['M1_ROOT']).resolve(),a.world,a.proof,a.trusted)
        print(json.dumps(r,sort_keys=True))
