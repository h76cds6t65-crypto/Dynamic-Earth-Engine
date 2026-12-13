"""Read-only ZIP preflight, trusted pins and quiescent local inputs only."""
import hashlib, json, re, stat
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(f, stream):
    if not stream:
        return digest(f.read())
    h = hashlib.sha256()
    for block in iter(lambda: f.read(262144), b''):
        h.update(block)
    return h.hexdigest()


def path_check(name):
    p = PurePosixPath(name)
    if (not name or p.is_absolute() or p.as_posix() != name or
            any(x in ('.', '..') for x in p.parts) or not p.parts or
            re.search(r'[\\:\x00-\x1f\x7f]', name)):
        raise ValueError('unsafe path: '+name)


def parse(raw):
    if not raw.endswith(b'\n'):
        raise ValueError('manifest newline')
    rows = {}
    for line in raw.decode('utf-8').splitlines():
        m = re.fullmatch(r'([0-9a-f]{64})  (.+)', line)
        if not m:
            raise ValueError('manifest syntax')
        pin, name = m.groups()
        path_check(name)
        if name in rows or name in ('SHA256SUMS.txt', 'DELTA_RESTORE.json'):
            raise ValueError('duplicate/reserved manifest path')
        rows[name] = pin
    if not rows:
        raise ValueError('empty manifest')
    return rows


def merge_unique(dest, rows):
    if dest.keys() & rows.keys():
        raise ValueError('cross-archive collision')
    names = dest.keys() | rows.keys()
    for name in names:
        if any(p.as_posix() in names for p in PurePosixPath(name).parents if p.parts):
            raise ValueError('file-directory collision')
    dest.update(rows)


def alias(meta, names, expected, required=True):
    vals = [meta[n] for n in names if n in meta]
    if (required and not vals) or any(type(v) is not type(expected) or v != expected for v in vals):
        raise ValueError('delta metadata: '+str(names))


def verify(directory, pins, *, streaming=False):
    if len(pins) < 2 or pins[0]['kind'] != 'base' or pins[1]['kind'] != 'cumulative' or any(p['kind'] != 'delta' for p in pins[2:]):
        raise ValueError('chain roles/order')
    if len({p['name'] for p in pins}) != len(pins):
        raise ValueError('duplicate archive')
    directory = Path(directory)
    all_rows, supplement, stages = {}, {}, []
    merged = b''
    for i, pin in enumerate(pins):
        name = pin['name']; path_check(name)
        if '/' in name:
            raise ValueError('archive basename')
        path = directory / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != pin['bytes']:
            raise ValueError('archive size/type')
        with path.open('rb') as f:
            if file_hash(f, streaming) != pin['sha256']:
                raise ValueError('outer digest')
        with ZipFile(path) as z:
            seen = set()
            for info in z.infolist():
                n = info.filename; path_check(n)
                if n != info.orig_filename or n in seen:
                    raise ValueError('duplicate/truncated member')
                seen.add(n)
                kind = stat.S_IFMT(info.external_attr >> 16)
                if info.is_dir() or kind not in (0, stat.S_IFREG) or info.flag_bits & 1:
                    raise ValueError('nonregular/encrypted member')
            raw = z.read('SHA256SUMS.txt'); rows = parse(raw)
            expected = set(rows) | {'SHA256SUMS.txt'} | ({'DELTA_RESTORE.json'} if i >= 2 else set())
            if seen != expected or len(rows) != pin['checks']:
                raise ValueError('archive inventory/count')
            if i >= 2:
                meta = json.loads(z.read('DELTA_RESTORE.json'))
                alias(meta, ('added_checks','delta_checks'), len(rows))
                alias(meta, ('parent_checks','parent_merged_checks'), len(supplement), required=False)
                if i == 2:
                    alias(meta, ('parent_archive',), pins[1]['name'])
                    alias(meta, ('parent_sha256',), pins[1]['sha256'])
                else:
                    alias(meta, ('parent_manifest_sha256','parent_merged_manifest_sha256'), digest(merged))
                alias(meta, ('merged_checks',), len(supplement)+len(rows))
                alias(meta, ('merged_manifest_sha256',), digest(merged+raw))
                if digest(merged+raw) != pin['merged']:
                    raise ValueError('external merged pin')
            merge_unique(all_rows, rows)
            if i >= 1:
                supplement.update(rows); merged += raw
            for n, h in rows.items():
                with z.open(n) as f:
                    if file_hash(f, streaming) != h:
                        raise ValueError('inner digest: '+n)
            stages.append({'name':name,'checks':len(rows),'merged':digest(merged) if i>=1 else None})
    return {'entries':all_rows,'stages':stages,'supplement_checks':len(supplement),'merged_manifest_sha256':digest(merged)}
