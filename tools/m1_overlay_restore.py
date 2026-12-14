"""Restore pinned public overlay capsules to a fresh tree; no authority activation."""
import argparse
import base64
import hashlib
import json
import re
import tempfile
import zlib
from pathlib import Path, PurePosixPath

MAX_FILE = 20 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_json(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def git_blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def safe_path(name):
    require(isinstance(name, str) and name and not re.search(r'[\\:\x00-\x1f\x7f]', name), 'unsafe path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix() == name and p.parts and all(x not in ('.', '..') for x in p.parts), 'unsafe path')
    require(name != 'SHA256SUMS.txt', 'root manifest is metadata, not overlay payload')
    return p


def expected_pins(inventory):
    require(inventory['schema'] == 1, 'inventory schema')
    require(all(re.fullmatch('[0-9a-f]{40}', inventory[k]) for k in ('base', 'parent')), 'source ref')
    pins = {}
    for ref, rows in [(inventory['base'], inventory['original20']), (inventory['parent'], [r for r in inventory['subsequent'] if r['kind'] == 'added'])]:
        for p in rows:
            name = p['path']; safe_path(name)
            require(name not in pins, 'duplicate path in inventory')
            require(type(p['size']) is int and 0 <= p['size'] <= MAX_FILE, 'file size')
            require(re.fullmatch('[0-9a-f]{40}', p['blob']), 'blob pin')
            if 'sha256' in p:
                require(re.fullmatch('[0-9a-f]{64}', p['sha256']), 'sha256 pin')
            pins[name] = {**p, 'ref':ref}
    require(bool(pins) and sum(p['size'] for p in pins.values()) <= MAX_TOTAL, 'inventory size')
    folded = {n.casefold() for n in pins}
    require(len(folded) == len(pins), 'case-fold collision')
    for name in pins:
        require(not any(parent.as_posix().casefold() in folded for parent in PurePosixPath(name).parents if parent.parts), 'file-directory collision')
    return pins


def decode(row, pin):
    require(row['path'] == pin['path'] and row['size'] == pin['size'] and row['blob'] == pin['blob'], 'capsule pin mismatch')
    data = row['data']; require(isinstance(data, list) and all(isinstance(s, str) for s in data), 'capsule encoding')
    require(sum(map(len,data)) <= 2 * (pin['size'] + 4096), 'encoded size bound')
    encoded = base64.b64decode(''.join(data), validate=True)
    if row['codec'] == 'deflate-raw-base64':
        d = zlib.decompressobj(-15)
        raw = d.decompress(encoded, pin['size'] + 1)
        require(d.eof and not d.unused_data and not d.unconsumed_tail, 'incomplete, trailing or oversized compressed data')
    elif row['codec'] == 'base64':
        raw = encoded
    else:
        raise ValueError('unknown codec')
    require(len(raw) == pin['size'] and git_blob(raw) == pin['blob'], 'payload size/blob mismatch')
    if 'sha256' in pin:
        require(hashlib.sha256(raw).hexdigest() == pin['sha256'], 'payload SHA256 mismatch')
    return raw


def restore(inventory, capsules, destination, *, allow_partial=False):
    pins = expected_pins(inventory); destination = Path(destination)
    require(not destination.exists() and not destination.is_symlink(), 'destination exists')
    supplied = {}; duplicates = 0; encoded_bytes = 0
    for cap in capsules:
        require(cap['schema'] == 1 and isinstance(cap['files'], list) and cap['files'], 'capsule schema')
        seen = set()
        for row in cap['files']:
            name = row['path']; safe_path(name)
            require(name not in seen and name in pins, 'duplicate/unexpected capsule path'); seen.add(name)
            pin = pins[name]; require(cap['ref'] == pin['ref'], 'capsule ref mismatch')
            raw = decode(row, pin); encoded_bytes += sum(map(len,row['data']))
            if name in supplied:
                require(supplied[name] == raw, 'conflicting duplicate'); duplicates += 1
            else:
                supplied[name] = raw
    missing = sorted(set(pins) - set(supplied))
    require(not missing or allow_partial, 'missing required files')
    require(bool(supplied), 'empty restore')
    with tempfile.TemporaryDirectory(prefix='.overlay-', dir=destination.parent) as tmp:
        stage = Path(tmp)/'payload'; stage.mkdir()
        for name, raw in sorted(supplied.items()):
            target = stage / name; target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(raw)
            require(target.read_bytes() == raw, 'staged byte mismatch')
        require(not destination.exists() and not destination.is_symlink(), 'destination changed')
        stage.rename(destination)
    return {'status':'PARTIAL_OVERLAY_RESTORED' if missing else 'OVERLAY_PAYLOAD_RESTORED',
            'restored':len(supplied),'expected':len(pins),'missing':missing,'duplicate_reuses':duplicates,
            'encoded_characters':encoded_bytes,'raw_bytes':sum(map(len,supplied.values())),
            'files':[{'path':n,'size':len(raw),'blob':git_blob(raw),'sha256':hashlib.sha256(raw).hexdigest()} for n,raw in sorted(supplied.items())],
            'authority_activation':'NOT_RUN'}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('inventory',type=Path); p.add_argument('destination',type=Path)
    p.add_argument('capsule',type=Path,nargs='+'); p.add_argument('--inventory-blob',required=True); p.add_argument('--allow-partial',action='store_true')
    a=p.parse_args(); raw=a.inventory.read_bytes(); require(git_blob(raw)==a.inventory_blob,'inventory blob mismatch')
    report=restore(json.loads(raw,object_pairs_hook=unique_json),[json.loads(c.read_bytes(),object_pairs_hook=unique_json) for c in a.capsule],a.destination,allow_partial=a.allow_partial)
    print(json.dumps(report,sort_keys=True)); return 0


if __name__=='__main__':
    raise SystemExit(main())
