"""Audit-only benchmark: rebuild each call versus explicit session compilation."""
import json
import platform
import statistics
import time
from src import state_inventory as inv, m0_v19 as r


def run(repeats=30):
    samples = [r.genesis('civil'), r.genesis('natural')]
    registry = inv.compile_registry()
    expected = [inv.audit_snapshot(s, registry) for s in samples]
    def measure(compiled):
        begin = time.perf_counter_ns()
        for _ in range(repeats):
            for state, result in zip(samples, expected):
                assert inv.audit_snapshot(state, registry if compiled else None) == result
        return (time.perf_counter_ns() - begin) / (repeats * len(samples) * 1e6)
    # Warm each route, alternate order, preserve all sample means (ms/audit).
    measure(False); measure(True)
    raw = {'rebuild': [], 'compiled': []}
    for i in range(5):
        for label in (('rebuild', 'compiled') if i % 2 == 0 else ('compiled', 'rebuild')):
            raw[label].append(measure(label == 'compiled'))
    median = {k: statistics.median(v) for k, v in raw.items()}
    return dict(python=platform.python_version(), platform=platform.platform(),
                repeats_per_sample=repeats*len(samples), profiles=['civil','natural'],
                raw_ms_per_audit=raw, median_ms_per_audit=median,
                reduction_percent=100*(1-median['compiled']/median['rebuild']),
                scope='warm audit-only; not cold/RSS/p95 or engine performance',
                equal=True, rule_counts=[len(x) for x in expected])

if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))
