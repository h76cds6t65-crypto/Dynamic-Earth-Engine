"""Pinned archive acquisition and fresh offline restoration; never admits a version."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler
from zipfile import ZipFile

try:
    from .audit_m0r236_chain import path_check, parse, merge_unique, alias, file_hash
except ImportError:
    from audit_m0r236_chain import path_check, parse, merge_unique, alias, file_hash

BLOCK = 262144
MISSING_ADDED = {'M0R243_tangent_DELTA.zip'}
MISSING_PARENT = {
    'M0R244_geoid_DELTA.zip', 'M0R245_saturated_DELTA.zip',
    'M0R246_contract_DELTA.zip', 'M0R247_e088_DELTA.zip',
    'M0R251_e047_DELTA.zip', 'M0R258_e002_e003_DELTA.zip',
    'M0R266_e017_DELTA.zip', 'M0R267_e018_DELTA(1).zip',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as f:
        return file_hash(f, True)


def valid_plan(plan):
    pins = plan['pins']
    require(plan['schema'] == 1 and type(plan['archive_count']) is int and
            len(pins) == plan['archive_count'] and len(pins) >= 2, 'plan count/schema')
    names = set()
    for i, p in enumerate(pins):
        n = p['name']; path_check(n)
        require('/' not in n and n.casefold() not in names, 'archive name collision')
        names.add(n.casefold())
        require(p['kind'] == ('base' if i == 0 else 'cumulative' if i == 1 else 'delta'), 'plan order')
        require(type(p['bytes']) is int and p['bytes'] > 0 and type(p['checks']) is int and p['checks'] > 0, 'plan size/count')
        require(re.fullmatch('[0-9a-f]{64}', p['sha256']), 'plan SHA')
        if i >= 2:
            require(re.fullmatch('[0-9a-f]{64}', p['merged']), 'merged pin')
    return pins


def valid_file(path, pin):
    return (not path.is_symlink() and path.is_file() and path.stat().st_size == pin['bytes']
            and digest(path) == pin['sha256'])


def open_local(path):
    require(not path.is_symlink() and path.is_file(), 'missing/nonregular mirror input')
    return path.open('rb')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('redirect refused; use explicit pinned source')


def https_factory(base, name, timeout):
    u = urlsplit(base)
    require(u.scheme == 'https' and u.hostname and not u.username and not u.password
            and not u.query and not u.fragment, 'invalid HTTPS base')
    return build_opener(NoRedirect()).open(base.rstrip('/') + '/' + quote(name, safe=''), timeout=timeout)


def publish(cache, pin, reader):
    target = cache / pin['name']
    h = hashlib.sha256(); total = 0
    fd, scratch = tempfile.mkstemp(prefix='.partial-', dir=cache)
    try:
        with os.fdopen(fd, 'wb') as dst, reader() as src:
            while block := src.read(BLOCK):
                total += len(block)
                require(total <= pin['bytes'], 'oversize')
                h.update(block); dst.write(block)
            require(total == pin['bytes'] and h.hexdigest() == pin['sha256'], 'size/hash mismatch')
            dst.flush(); os.fsync(dst.fileno())
        os.link(scratch, target)  # No overwrite; same-filesystem publication.
        return total
    finally:
        Path(scratch).unlink(missing_ok=True)


def acquire(plan, cache, mirrors, *, online=False, https_bases=(), attempts=2, timeout=8, remote=https_factory):
    pins = valid_plan(plan); cache = Path(cache); mirrors = [Path(m) for m in mirrors]
    require(type(attempts) is int and 1 <= attempts <= 3 and 0 < timeout <= 30, 'retry/timeout bounds')
    require(not cache.is_symlink(), 'cache symlink')
    cache.mkdir(parents=True, exist_ok=True)
    events = []; copied = 0; hits = 0; failed = []
    for pin in pins:
        n = pin['name']; target = cache / n
        if target.exists() or target.is_symlink():
            if valid_file(target, pin):
                hits += 1; events.append([n, 'cache', 'VERIFIED']); continue
            events.append([n, 'cache', 'CONFLICT_PRESERVED']); failed.append(n); continue
        routes = [(f'mirror-{i}', lambda p=m/n: open_local(p), 1) for i, m in enumerate(mirrors)]
        if online:
            routes += [(f'https-{i}', lambda b=b: remote(b, n, timeout), attempts) for i, b in enumerate(https_bases)]
        ok = False
        for label, reader, count in routes:
            for _ in range(count):
                try:
                    copied += publish(cache, pin, reader)
                    events.append([n, label, 'VERIFIED']); ok = True; break
                except (OSError, ValueError) as exc:
                    events.append([n, label, type(exc).__name__])
            if ok:
                break
        if not ok:
            failed.append(n)
    return {'status': 'ACQUIRED' if not failed else 'BLOCKED', 'verified': len(pins)-len(failed),
            'cache_hits': hits, 'copied_bytes': copied, 'failed': failed, 'events': events}


def strict_object(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, 'duplicate JSON key'); out[k] = v
    return out


def verify_chain(plan, cache):
    pins = valid_plan(plan); cache = Path(cache); entries = {}; stages = []; merged = b''; sup = 0
    for i, p in enumerate(pins):
        n = p['name']; path = cache/n
        require(valid_file(path, p), 'outer pin: '+n)
        with ZipFile(path) as z:
            seen = set()
            for info in z.infolist():
                k = info.filename; path_check(k)
                require(k == info.orig_filename and k not in seen, 'duplicate/truncated member')
                seen.add(k)
                require(not info.is_dir() and stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG)
                        and not info.flag_bits & 1, 'nonregular/encrypted member')
            raw = z.read('SHA256SUMS.txt'); rows = parse(raw)
            require(seen == set(rows) | {'SHA256SUMS.txt'} | ({'DELTA_RESTORE.json'} if i >= 2 else set())
                    and len(rows) == p['checks'], 'inventory/count: '+n)
            if i >= 2:
                meta = json.loads(z.read('DELTA_RESTORE.json'), object_pairs_hook=strict_object)
                alias(meta, ('added_checks','delta_checks','new_checks','delta_entries','entries','checksum_entries','additions'), len(rows), required=n not in MISSING_ADDED)
                alias(meta, ('parent_checks','parent_merged_checks','parent_supplement_checks','parent_entries'), sup, required=False)
                if i == 2 or n == 'M0R268_native_addendum_DELTA.zip':
                    alias(meta, ('parent_archive',) if i == 2 else ('parent',), pins[i-1]['name'])
                    alias(meta, ('parent_sha256',), pins[i-1]['sha256'])
                else:
                    alias(meta, ('parent_manifest_sha256','parent_merged_manifest_sha256','parent_merged_sha256'), hashlib.sha256(merged).hexdigest(), required=n not in MISSING_PARENT)
                alias(meta, ('merged_checks','merged_entries'), sup+len(rows))
                alias(meta, ('merged_manifest_sha256',), hashlib.sha256(merged+raw).hexdigest())
                require(hashlib.sha256(merged+raw).hexdigest() == p['merged'], 'external merged pin')
            merge_unique(entries, rows)
            for k, h in rows.items():
                with z.open(k) as f:
                    require(file_hash(f, True) == h, 'inner digest: '+k)
            if i >= 1:
                sup += len(rows); merged += raw
            stages.append({'name':n,'checks':len(rows),'merged':hashlib.sha256(merged).hexdigest() if i else None})
    return {'entries':entries,'stages':stages,'supplement_checks':sup,'merged_manifest_sha256':hashlib.sha256(merged).hexdigest()}


def restore(plan, cache, destination):
    destination = Path(destination); cache = Path(cache)
    require(not destination.exists() and not destination.is_symlink(), 'destination exists')
    verified = verify_chain(plan, cache)
    with tempfile.TemporaryDirectory(prefix='.restore-', dir=destination.parent) as temp:
        stage = Path(temp)/'payload'; stage.mkdir()
        for p in valid_plan(plan):
            with ZipFile(cache/p['name']) as z:
                for k in parse(z.read('SHA256SUMS.txt')):
                    target = stage/k; target.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(k) as src, target.open('xb') as dst:
                        shutil.copyfileobj(src, dst, BLOCK)
        for k, h in verified['entries'].items():
            require(digest(stage/k) == h, 'restored digest: '+k)
        require({p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()} == set(verified['entries']), 'restored inventory')
        if plan.get('original_v011'):
            matches = [k for k in verified['entries'] if Path(k).name == 'Dynamic_Earth_Engine_v0.11.zip']
            require(len(matches) == 1 and digest(stage/matches[0]) == plan['original_v011'], 'original v0.11 pin')
        require(not destination.exists() and not destination.is_symlink(), 'destination changed')
        stage.rename(destination)
    return {'status':'ARCHIVE_PAYLOAD_RESTORED','files':len(verified['entries']),
            'supplement_checks':verified['supplement_checks'],'merged_manifest_sha256':verified['merged_manifest_sha256'],
            'original_v011_verified':bool(plan.get('original_v011')),'public_overlays':'NOT_INCLUDED'}


def probe_git(url):
    try:
        p = subprocess.run(['git','ls-remote',url,'refs/heads/handoff'], capture_output=True, text=True, timeout=8,
                           env={**os.environ,'GIT_TERMINAL_PROMPT':'0'})
        return {'returncode':p.returncode,'status':'AVAILABLE' if p.returncode == 0 else 'DNS_FAILURE' if 'Could not resolve host' in p.stderr else 'UNAVAILABLE'}
    except (OSError, subprocess.TimeoutExpired):
        return {'status':'UNAVAILABLE_OR_TIMEOUT'}


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('plan',type=Path); p.add_argument('cache',type=Path)
    p.add_argument('--mirror',action='append',default=[]); p.add_argument('--https-base',action='append',default=[])
    p.add_argument('--online',action='store_true'); p.add_argument('--destination',type=Path); p.add_argument('--probe-git')
    a = p.parse_args(); plan = json.loads(a.plan.read_text(),object_pairs_hook=strict_object)
    result = {'acquisition':acquire(plan,a.cache,a.mirror,online=a.online,https_bases=a.https_base)}
    if a.online and a.probe_git:
        result['git_probe'] = probe_git(a.probe_git)
    if result['acquisition']['status'] != 'ACQUIRED':
        print(json.dumps(result,sort_keys=True)); return 2
    if a.destination:
        result['restore'] = restore(plan,a.cache,a.destination)
    print(json.dumps(result,sort_keys=True)); return 0


if __name__ == '__main__':
    raise SystemExit(main())
