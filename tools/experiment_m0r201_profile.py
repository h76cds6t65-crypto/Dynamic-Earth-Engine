"""Single process, per-call instrumentation only. Do not time paired runs here."""
from collections import Counter
from pathlib import Path
from contextlib import ExitStack
import json
import platform
import sqlite3
import tempfile
from time import perf_counter_ns
from unittest.mock import patch

from src.streaming_history_candidate import StreamingWorld
from src.streaming_capture_candidate import capture_streaming
from src.regional_delivery_candidate import render
from tools.experiment_m0r185_capture import build, run
from tools.experiment_m0r198_delivery import bundle, payload

LENGTHS = (2, 17, 65, 129)


class Meter:
    def __init__(self):
        self.inclusive = Counter()
        self.exclusive = Counter()
        self.calls = Counter()
        self.stack = []

    def wrap(self, label, fn):
        def timed(*args, **kwargs):
            self.calls[label] += 1
            self.stack.append(label)
            start = perf_counter_ns()
            try:
                return fn(*args, **kwargs)
            finally:
                elapsed = perf_counter_ns()-start
                self.stack.pop()
                self.inclusive[label] += elapsed
                self.exclusive[label] += elapsed
                if self.stack:
                    self.exclusive[self.stack[-1]] -= elapsed
        return timed

    def profile(self, fn):
        timed = self.wrap
        connect = sqlite3.connect
        class Cursor(sqlite3.Cursor):
            __next__ = timed('sqlite', sqlite3.Cursor.__next__)
            fetchone = timed('sqlite', sqlite3.Cursor.fetchone)
            close = timed('sqlite', sqlite3.Cursor.close)

        class DB(sqlite3.Connection):
            def execute(self, *args):
                return self.cursor(factory=Cursor).execute(*args)
            execute = timed('sqlite', execute)
            close = timed('sqlite', sqlite3.Connection.close)

        def open_db(*args, **kwargs):
            return connect(*args, factory=DB, **kwargs)

        with ExitStack() as stack:
            for obj, name, label in ((json, 'loads', 'decode'), (json, 'dumps', 'encode'),
                                     (StreamingWorld, '_verify', 'verify'),
                                     (StreamingWorld, '_advance', 'advance')):
                stack.enter_context(patch.object(obj, name, timed(label, getattr(obj, name))))
            stack.enter_context(patch.object(sqlite3, 'connect', timed('sqlite', open_db)))
            result = timed('other', fn)()
        assert not self.stack and sum(self.exclusive.values()) == self.inclusive['other']
        assert min(self.exclusive.values()) >= 0
        return result, dict(inclusive_ns=self.inclusive, exclusive_ns=self.exclusive, calls=self.calls)


def delivery(b, capture, meter=None):
    sources = {d[6]:(d[3], capture(d[4], d[0], d[1], d[7])) for d in b[0]}
    deliver = render if meter is None else meter.wrap('render', render)
    return deliver(b[2], b[2].pin, sources, b[4], mode='joined')


def profile():
    rows = []
    with tempfile.TemporaryDirectory() as d:
        for count in LENGTHS:
            root = Path(d) / str(count)
            root.mkdir()
            a = build(root, 0, count-1)
            ref = run(a, capture_streaming)
            out, row = Meter().profile(lambda:run(a, capture_streaming))
            assert out == ref and row['calls']['advance'] == count and a[0].read_bytes() == a[-1]
            rows.append(dict(row, commits=count, db_bytes=len(a[-1]), payload_bytes=len(out.payload.encode())))
        b = bundle(d)
        timer = Meter()
        out, row = timer.profile(lambda:delivery(b, capture_streaming, timer))
        assert out == payload(b, False, 'joined') and row['calls']['advance'] == 16
    return dict(python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                histories=rows, joined_8_domains=row)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('requires assertions')
    print(json.dumps(profile(), sort_keys=True))
