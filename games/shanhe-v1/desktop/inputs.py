"""Verify the pinned 13-file desktop delivery. No external tools or network."""
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'deliveries' / 'shanhe-20261230'
MANIFEST = 'd623bc2bb410d19caccdb780760c030c2081de3713d47db7885de41bc4464767'


def check(data, sha, length=None):
    if hashlib.sha256(data).hexdigest() != sha or (length is not None and len(data) != length):
        raise ValueError('Input checksum or size mismatch: ' + sha)
    return data


def safe(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or ':' in name or '\\' in name or str(path) != name:
        raise ValueError(name)
    return name


def bundle(root=ROOT, only=None):
    raw = check((root / 'manifest.json').read_bytes(), MANIFEST)
    for entry in json.loads(raw):
        if only and entry['id'] not in only:
            continue
        data = b''.join(check((root / safe(p['file'])).read_bytes(),p['sha256'],p['bytes'])
                        for p in entry['parts'])
        check(data, entry['sha256'], entry['size'])
        if entry['id'] == 3:
            yield 3, {'preview.webp':data}
            continue
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            items = [i for i in z.infolist() if not i.is_dir()]
            files = {safe(i.filename):z.read(i) for i in items}
            if len(files) != len(items):
                raise ValueError('Duplicate member')
            yield entry['id'], files


def family(patch):
    """Decode the pinned, additive Git patch without executing scripts."""
    out = {}
    for change in patch.split(b'\ndiff --git a/')[1:]:
        head, _, body = change.partition(b'\n')
        name = safe(head.split(b' b/')[0].decode())
        if not body.startswith(b'new file mode ') or name in out:
            raise ValueError(name)
        if b'\nGIT binary patch\n' in body[:256]:
            lit = body.split(b'\nGIT binary patch\nliteral ',1)[1].split(b'\n\n',1)[0]
            size, *pieces = lit.split(b'\n')
            packed = bytearray()
            for row in pieces:
                length = row[0] - (64 if row[0] <= 90 else 70)
                packed.extend(base64.b85decode(row[1:])[:length])
            data = zlib.decompress(packed)
            if len(data) != int(size):
                raise ValueError(name)
        elif b'\n@@ ' in body:
            lines = re.split(rb'\n@@ -0,0 \+1(?:,[0-9]+)? @@\n',body,1)[1].split(b'\n')
            buf = bytearray()
            for row in lines:
                if row.startswith(b'+'):
                    buf.extend(row[1:] + b'\n')
                elif row.startswith(b'\\ No newline'):
                    del buf[-1:]
                else:
                    break
            data = bytes(buf)
        else:
            data = b''
        out[name] = data
    checks = out['WORLD_SHA256SUMS.txt'].decode().splitlines()
    if len(checks) != 508 or len(out) != 509:
        raise ValueError('Incomplete family patch')
    for line in checks:
        sha, name = line.split('  ',1)
        check(out[name], sha)
    return out
