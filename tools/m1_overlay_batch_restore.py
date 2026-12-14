"""Verify a pinned public-only workflow ZIP; restore to a fresh overlay, never activate."""
import argparse
import hashlib
import io
import json
import stat
import tempfile
from pathlib import Path
from zipfile import ZipFile
from m1_overlay_restore import expected_pins, git_blob, require, unique_json

LIMIT = 64 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory(z):
    files = z.infolist()
    names = [v.filename for v in files]
    require(len(names) == len(set(names)), 'duplicate ZIP entry')
    require(all(v.filename == v.orig_filename and not v.is_dir() and
                stat.S_IFMT(v.external_attr >> 16) in (0, stat.S_IFREG) and
                not v.flag_bits & 1 for v in files), 'nonregular ZIP entry')
    require(sum(v.file_size for v in files) <= LIMIT, 'ZIP size limit')
    return set(names)


def restore(artifact, destination, archive_sha, inventory_blob, prior_roots=()):
    artifact, destination = Path(artifact), Path(destination)
    require(not destination.exists() and not destination.is_symlink(), 'destination exists')
    require(artifact.stat().st_size <= LIMIT, 'outer archive size limit')
    outer = artifact.read_bytes()
    require(sha(outer) == archive_sha, 'outer SHA256 mismatch')
    with ZipFile(io.BytesIO(outer)) as z:
        require(inventory(z) == {'public-overlay.zip'}, 'outer inventory mismatch')
        inner = z.read('public-overlay.zip')
    reused, rows = [], []
    with ZipFile(io.BytesIO(inner)) as z:
        names = inventory(z)
        raw = z.read('inventory.json')
        require(git_blob(raw) == inventory_blob, 'inventory blob mismatch')
        pins = expected_pins(json.loads(raw, object_pairs_hook=unique_json))
        require(names == {'inventory.json'} | {'payload/'+n for n in pins}, 'inner inventory mismatch')
        with tempfile.TemporaryDirectory(prefix='.batch-', dir=destination.parent) as tmp:
            stage = Path(tmp)/'payload'; stage.mkdir()
            for name, pin in sorted(pins.items()):
                member = 'payload/'+name
                require(z.getinfo(member).file_size == pin['size'], 'member size mismatch')
                data = z.read(member)
                require(len(data) == pin['size'] and git_blob(data) == pin['blob'], 'member blob mismatch: '+name)
                require('sha256' not in pin or sha(data) == pin['sha256'], 'member SHA256 mismatch: '+name)
                for i, root in enumerate(prior_roots):
                    existing = Path(root)/name
                    if existing.exists() or existing.is_symlink():
                        require(existing.is_file() and not existing.is_symlink() and existing.read_bytes() == data, 'prior conflict: '+name)
                        reused.append([i, name])
                target = stage/name; target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as f:
                    f.write(data)
                require(target.read_bytes() == data, 'staged byte mismatch')
                rows.append({'path':name,'size':len(data),'blob':git_blob(data),'sha256':sha(data)})
            require(not destination.exists() and not destination.is_symlink(), 'destination changed')
            stage.rename(destination)
    return {'status':'PUBLIC_OVERLAY_PAYLOAD_RESTORED','restored':len(rows),'raw_bytes':sum(r['size'] for r in rows),
            'outer_sha256':sha(outer),'inner_sha256':sha(inner),'inventory_blob':inventory_blob,
            'prior_matches':reused,'files':rows,'authority_activation':'NOT_RUN'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('artifact'); p.add_argument('destination'); p.add_argument('--archive-sha256',required=True)
    p.add_argument('--inventory-blob',required=True); p.add_argument('--prior-root',action='append',default=[])
    a=p.parse_args()
    print(json.dumps(restore(a.artifact,a.destination,a.archive_sha256,a.inventory_blob,a.prior_root),indent=2,sort_keys=True))


if __name__=='__main__':main()
