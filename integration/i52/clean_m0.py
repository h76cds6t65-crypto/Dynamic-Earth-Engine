"""LC07 bounded, offline M0 candidate smoke; no formal admission or migration.
Run with Python -I -S -B and a separately recovered positive source directory.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import socket
import sqlite3
import sys
import tempfile
import time

PIN = 'a7578392cdc52f7c125b7df14726d72aff5d85e81691fe23b40031cbb7d4cfb2'
MODEL = 'schema19-natural-lc07'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def preflight(root):
    if root.name != 'positive':
        return 'EXPECTED_POSITIVE_DIRECTORY'
    m = root.parent / 'SHA256_MANIFEST.json'
    if not m.is_file() or sha(m) != PIN:
        return 'SOURCE_MANIFEST_MISSING_OR_MISMATCH'
    rows = json.loads(m.read_text())
    expected_paths = {name for name in rows if name.startswith('positive/')}
    for name, expected in sorted(rows.items()):
        if not name.startswith('positive/'):
            continue
        p = root.parent / name
        if p.is_symlink() or not p.is_file():
            return 'MISSING_PINNED_SOURCE:' + name
        if sha(p) != expected:
            return 'MISMATCH_PINNED_SOURCE:' + name
    actual = {p.relative_to(root.parent).as_posix() for p in root.rglob('*') if p.is_file()}
    if actual != expected_paths or any(p.is_symlink() for p in root.rglob('*')):
        return 'UNEXPECTED_SOURCE_INVENTORY'
    return None


def deny_network(event, args):
    if event.startswith('socket.'):
        raise PermissionError('LC07 Python socket audit guard')


def need(ok, label):
    if not ok:
        raise RuntimeError(label)


def fork_crash(call, expected):
    pid = os.fork()
    if pid == 0:
        try:
            call()
        except BaseException:
            os._exit(90)
        os._exit(91)
    _, status = os.waitpid(pid, 0)
    need(os.waitstatus_to_exitcode(status) == expected, 'unexpected crash status')


def fixture(root):
    sys.path.insert(0, str(root))
    from src import m0_v19 as m, core_recovery_audit as audit
    from src.m0 import digest, Rejected
    from src import road_natural
    with tempfile.TemporaryDirectory(prefix='lc07-') as tmp:
        db, receiver, restored = (Path(tmp) / x for x in ('world.db', 'inbox.db', 'restored.db'))
        w = m.World(db, profile='natural')
        opening = w.verify()
        p = m.command('coast', 0, 'sea_level', profile='natural', level_mm=5000)
        r = w.execute('coordinator', p, 1)
        need(w.execute('coordinator', p, 1) == r, 'retry receipt')
        w.checkpoint()
        before = audit.fingerprints(w)
        w.close()
        q = m.command('step', 1, 'step', profile='natural', to=1000000)

        def crash_step(when):
            w = m.World(db, profile='natural')
            w.execute('coordinator', q, 1, _crash=when)

        fork_crash(lambda: crash_step('before'), 81)
        w = m.World(db, profile='natural')
        need(audit.fingerprints(w) == before, 'rollback fingerprints')
        w.close()
        fork_crash(lambda: crash_step('after'), 82)
        w = m.World(db, profile='natural')
        state = w.verify()
        need(state['version'] == 2 and state['tick'] == 1000000, 'durable clock')
        need(w.execute('coordinator', q, 1)['state_hash'] == digest(state), 'post-crash retry')
        try:
            w.execute('coordinator', m.command('stale', 0, 'step', profile='natural', to=2000000), 1)
        except Rejected:
            pass
        else:
            raise RuntimeError('stale command accepted')
        road_natural.verify(state['natural'], state['tick'])
        w.checkpoint()
        w.close()

        def crash_delivery():
            w = m.World(db, profile='natural')
            inbox = m.Inbox(receiver, profile='natural')
            w.deliver(inbox, _crash=True)

        fork_crash(crash_delivery, 83)
        w = m.World(db, profile='natural')
        inbox = m.Inbox(receiver, profile='natural')
        need(inbox.count() == 1, 'receiver commit')
        need(w.deliver(inbox) == 2 and inbox.count() == 2 and w.deliver(inbox) == 0, 'idempotent outbox')
        inbox.close()
        need(audit.outbox_equal_sql(w.db) and audit.outbox_equal_reference(w.db), 'outbox closure')
        fingerprints = audit.fingerprints(w)
        need(w.db.execute('pragma integrity_check').fetchall() == [('ok',)], 'integrity')
        need(not w.db.execute('pragma foreign_key_check').fetchall(), 'foreign keys')
        w.close()
        need(m.recover_copy(db, restored, profile='natural') == state, 'recovery state')
        w = m.World(restored, profile='natural')
        need(audit.fingerprints(w) == fingerprints, 'recovery fingerprints')
        w.close()
        n = state['natural']
        water = sum(n['water_ng'].values()) - (n['initial_ng'] + n['rain_in_ng'] + n['sea_in_ng'] - n['sea_out_ng'] - n['irrigation_out_ng'])
        solid = sum(n['bed_solid_ng'].values()) + sum(n['suspended_ng'].values()) + n['sediment_out_ng'] - n['initial_solid_ng']
        need(water == solid == 0 and opening['tick'] == 0, 'mass')
        return dict(model=MODEL, version=2, tick_ns=state['tick'], fingerprints=fingerprints,
                    water_residual_ng=water, solid_residual_ng=solid, crash_codes=[81,82,83],
                    receiver_events=2, db_bytes=db.stat().st_size, recovery='EXACT_LOGICAL')


def main():
    if len(sys.argv) != 2:
        print(json.dumps({'status':'BLOCKED','reason':'SUPPLY_RECOVERED_POSITIVE_ROOT'})); return 2
    root = Path(sys.argv[1]).resolve()
    problem = preflight(root)
    if problem:
        print(json.dumps({'status':'BLOCKED','reason':problem,'repair':'restore exact pinned source from preserved archive'})); return 2
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, 'use -I -S -B')
    resource.setrlimit(resource.RLIMIT_AS, (256*1024**2, 256*1024**2))
    resource.setrlimit(resource.RLIMIT_CPU, (15,15))
    sys.addaudithook(deny_network)
    try:
        socket.socket()
    except PermissionError:
        pass
    else:
        raise RuntimeError('socket guard not installed')
    start = time.monotonic()
    result = fixture(root)
    result.update(status='PASS_BOUNDED_LOCAL', python=sys.version.split()[0], sqlite=sqlite3.sqlite_version,
                  rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  wall_seconds=time.monotonic()-start, limits={'address_space_bytes':256*1024**2,'cpu_seconds_per_process':15},
                  network='PYTHON_SOCKET_AUDIT_GUARD_NOT_OS_SANDBOX', formal='NOT_ADMITTED')
    print(json.dumps(result,sort_keys=True)); return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        # Do not echo user paths, arbitrary environment variables or raw exception payload.
        print(json.dumps({'status':'FAIL','reason_type':type(exc).__name__,'repair':'check pinned runtime and fixture'}))
        sys.exit(1)
