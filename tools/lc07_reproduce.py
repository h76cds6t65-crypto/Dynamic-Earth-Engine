"""Bounded LC07 reproduction; run with python -I -S -B tools/lc07_reproduce.py."""
import argparse
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile


def emit(status, **fields):
    print(json.dumps(dict(status=status, **fields), sort_keys=True))


def run(root, partition, low_memory=False, simulate_missing_sqlite=False):
    # This is a cooperative Python audit guard, NOT an OS sandbox.
    blocked = []
    def deny(event, args):
        if event.startswith('socket.'):
            blocked.append(event)
            raise PermissionError('LC07 network disabled')
    sys.addaudithook(deny)
    if low_memory:
        try:
            import resource
            cap = 256 * 1024 * 1024
            soft, hard = resource.getrlimit(resource.RLIMIT_AS)
            if soft != resource.RLIM_INFINITY:
                cap = min(cap, soft)
            resource.setrlimit(resource.RLIMIT_AS, (cap, hard))
        except (ImportError, OSError, ValueError):
            emit('BLOCKED', code='RESOURCE_LIMIT_UNAVAILABLE'); return 3
    if not (root / 'src' / 'm0_v19.py').is_file():
        emit('BLOCKED', code='SOURCE_MISSING', repair='Restore verified engine source archive'); return 3
    try:
        if simulate_missing_sqlite:
            raise ImportError('injected sqlite3 absence')
        sqlite = importlib.import_module('sqlite3')
    except ImportError:
        emit('BLOCKED', code='SQLITE_UNAVAILABLE', repair='Use Python with sqlite3 support'); return 3
    sys.path.insert(0, str(root))
    try:
        import socket
        try:
            socket.socket()
        except PermissionError:
            if 'socket.__new__' not in blocked:
                raise AssertionError('audit guard not reached')
        else:
            raise AssertionError('network guard failed')
        from src import m0_v19 as r, core_recovery_audit as audit, road_villages as v
        from src.m0 import digest
        events = []
        with tempfile.TemporaryDirectory(prefix='lc07-') as d:
            p = Path(d) / 'world.db'
            w = r.World(p, partition=partition)
            try:
                for actor, op, args in [('coordinator','birth',dict(village='A',count=2)),('coordinator','step',dict(to=v.CYCLE))]:
                    s = w.snapshot()
                    cmd = r.command('lc07-'+str(len(events)), s['version'], op, **args)
                    receipt = w.execute(actor, cmd, s['generation'])
                    if w.execute(actor, cmd, w.snapshot()['generation']) != receipt:
                        raise AssertionError('duplicate changed receipt')
                    events.append(dict(receipt=digest(receipt),state=digest(w.snapshot())))
                w.checkpoint(); fp = audit.fingerprints(w); w.verify()
            finally:
                w.close()
            w = r.World(p, partition=None)
            try:
                if audit.fingerprints(w) != fp:
                    raise AssertionError('reopen differs')
                w.verify()
            finally:
                w.close()
        emit('PASS', python=list(sys.version_info[:3]), sqlite=sqlite.sqlite_version,
             network_guard='python_audit_only', low_memory=low_memory,
             partition=partition, result=dict(events=events, final=fp))
        return 0
    except Exception as exc:
        # Deliberately no raw exception, traceback, environment or path.
        emit('FAIL', code='FIXTURE_FAILED', exception_type=type(exc).__name__); return 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--partition',choices=('serial','2x2'),default='serial')
    p.add_argument('--low-memory',action='store_true')
    p.add_argument('--simulate-missing-sqlite',action='store_true')
    a = p.parse_args()
    return run(a.root, None if a.partition=='serial' else (2,2), a.low_memory,a.simulate_missing_sqlite)


if __name__ == '__main__':
    sys.exit(main())
